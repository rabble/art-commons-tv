"""Category-balanced selection for partial backfills (e.g. "5k works spread across categories").

Two stages:
- ``select_for_build``: before downloading, pick which discovered works to build, using the
  metadata rule matcher as a rough category signal (unmatched works form their own bucket).
- ``select_for_publish``: after ``llm-tag``, pick which built works to upload/sync, using the
  LLM's primary category and counting works that are already live.
Unpicked works get status ``deferred`` (never deleted); a later, larger selection revives them.
"""

from __future__ import annotations

import heapq
import json
from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass

from commons_pipeline.curate import match_category_rules
from commons_pipeline.state import StateDB

UNMATCHED = "_unmatched"


@dataclass(frozen=True)
class BalanceItem:
    id: str
    institution: str
    category: str
    order: int  # deterministic shuffle key (rand_key) within a category/institution


@dataclass
class SelectionResult:
    selected: int = 0
    deferred: int = 0
    by_category: dict[str, int] | None = None


def balanced_pick(items: Iterable[BalanceItem], target: int, existing: dict[str, int] | None = None) -> list[str]:
    """Water-fill: repeatedly take from the category with the fewest works (existing + picked),
    rotating institutions within a category. Ties break by category name (deterministic)."""
    queues: dict[str, dict[str, deque[BalanceItem]]] = defaultdict(lambda: defaultdict(deque))
    for item in sorted(items, key=lambda i: (i.order, i.id)):
        queues[item.category][item.institution].append(item)
    inst_cycle = {cat: deque(sorted(insts)) for cat, insts in queues.items()}
    counts = dict(existing or {})
    heap = [(counts.get(cat, 0), cat) for cat in queues]
    heapq.heapify(heap)
    picked: list[str] = []
    while heap and len(picked) < target:
        count, cat = heapq.heappop(heap)
        cycle = inst_cycle[cat]
        while cycle and not queues[cat][cycle[0]]:
            cycle.popleft()
        if not cycle:
            continue  # category exhausted
        inst = cycle[0]
        cycle.rotate(-1)
        picked.append(queues[cat][inst].popleft().id)
        heapq.heappush(heap, (count + 1, cat))
    return picked


def _apply(state: StateDB, items: list[BalanceItem], picked: list[str], keep_status: str) -> SelectionResult:
    chosen = set(picked)
    state.set_status_many([i.id for i in items if i.id in chosen], keep_status)
    state.set_status_many([i.id for i in items if i.id not in chosen], "deferred")
    by_cat: dict[str, int] = defaultdict(int)
    for item in items:
        if item.id in chosen:
            by_cat[item.category] += 1
    return SelectionResult(selected=len(chosen), deferred=len(items) - len(chosen), by_category=dict(by_cat))


def select_for_build(state: StateDB, target: int) -> SelectionResult:
    """Choose up to ``target`` not-yet-built works (discovered or deferred) to build."""
    items: list[BalanceItem] = []
    for status in ("discovered", "deferred"):
        for row in state.iter_by_status(status):
            if row.curated_json is not None or not row.raw_json:
                continue  # built-but-deferred works are handled by select_for_publish
            cats = match_category_rules(row.raw())
            order = row.rand_key if row.rand_key is not None else state.assign_rand_key(row.id)
            items.append(BalanceItem(row.id, row.institution_slug, cats[0] if cats else UNMATCHED, order))
    return _apply(state, items, balanced_pick(items, target), "discovered")


def _live_category_counts(state: StateDB) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for status in ("uploaded", "d1_synced"):
        for row in state.iter_by_status(status):
            if row.curated_json:
                cats = json.loads(row.curated_json).get("categories") or []
                if cats:
                    counts[cats[0]] += 1
    return dict(counts)


def select_for_publish(state: StateDB, target: int) -> SelectionResult:
    """Choose up to ``target`` LLM-tagged, built, not-yet-uploaded works to publish."""
    items: list[BalanceItem] = []
    for status in ("transcoded", "deferred"):
        for row in state.iter_by_status(status):
            if row.curated_json is None or row.r2_uploaded:
                continue
            tag = state.llm_tag_for(row.id)
            if not tag or not tag["wall_worthy"] or not tag["categories"]:
                continue  # untagged works are never published from here
            order = row.rand_key if row.rand_key is not None else state.assign_rand_key(row.id)
            items.append(BalanceItem(row.id, row.institution_slug, tag["categories"][0], order))
    picked = balanced_pick(items, target, existing=_live_category_counts(state))
    return _apply(state, items, picked, "transcoded")
