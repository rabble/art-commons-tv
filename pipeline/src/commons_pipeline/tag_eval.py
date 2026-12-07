"""Run the LLM tagger over a labelled item set and score it against gold categories."""

from __future__ import annotations

import concurrent.futures as cf
import json
from collections import Counter
from pathlib import Path
from typing import Any

from commons_pipeline.llm_tag import LLMTagger
from commons_pipeline.models import CATEGORY_SLUGS


def run_predictions(
    items: list[dict[str, Any]],
    tagger: LLMTagger,
    out_path: Path,
    *,
    workers: int = 6,
) -> dict[str, dict[str, Any]]:
    """Tag each item ({id, thumb, metadata}); resumable via out_path (already-tagged ids skipped)."""
    preds: dict[str, dict[str, Any]] = json.loads(out_path.read_text()) if out_path.exists() else {}
    todo = [it for it in items if it["id"] not in preds]

    def one(item: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        try:
            r = tagger.tag(Path(item["thumb"]), item.get("metadata") or {})
            return item["id"], {"categories": r.categories, "wall_worthy": r.wall_worthy, "reason": r.reason}
        except RuntimeError as exc:
            return item["id"], {"error": str(exc)}

    with cf.ThreadPoolExecutor(max_workers=workers) as pool:
        for n, (id_, pred) in enumerate(pool.map(one, todo), 1):
            preds[id_] = pred
            if n % 10 == 0 or n == len(todo):
                out_path.write_text(json.dumps(preds, ensure_ascii=False, indent=1))
    out_path.write_text(json.dumps(preds, ensure_ascii=False, indent=1))
    return preds


def score(preds: dict[str, list[str]], gold: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Score predicted category lists against gold.

    A predicted slug counts as correct if it is in gold.categories or gold.acceptable_extra.
    Recall is measured against gold.categories only. ``wrong_landscapes`` counts works
    labelled landscapes whose gold labels (incl. extras) don't allow it - the failure mode
    that motivated the tagger.
    """
    tp: Counter[str] = Counter()
    fp: Counter[str] = Counter()
    fn: Counter[str] = Counter()
    hit: Counter[str] = Counter()  # required slugs that were predicted (recall numerator)
    exact = primary_ok = any_ok = all_precise = wrong_landscapes = n = 0
    for id_, g in gold.items():
        if id_ not in preds:
            continue
        n += 1
        pred = list(preds[id_])
        required = set(g.get("categories") or [])
        allowed = required | set(g.get("acceptable_extra") or [])
        for s in pred:
            (tp if s in allowed else fp)[s] += 1
        for s in required:
            (hit if s in pred else fn)[s] += 1
        exact += set(pred) == required
        primary_ok += bool(pred) and pred[0] in allowed or (not pred and not required)
        any_ok += bool(set(pred) & allowed) or (not pred and not required)
        all_precise += set(pred) <= allowed and (bool(pred) or not required)
        wrong_landscapes += "landscapes" in pred and "landscapes" not in allowed
    per_cat = {}
    for s in CATEGORY_SLUGS:
        p_den, r_den = tp[s] + fp[s], hit[s] + fn[s]
        if p_den or r_den:
            per_cat[s] = {
                "precision": round(tp[s] / p_den, 2) if p_den else None,
                "recall": round(hit[s] / r_den, 2) if r_den else None,
                "support": r_den,
            }
    tot_tp, tot_fp = sum(tp.values()), sum(fp.values())
    tot_hit, tot_fn = sum(hit.values()), sum(fn.values())
    return {
        "n": n,
        "micro_precision": round(tot_tp / (tot_tp + tot_fp), 3) if tot_tp + tot_fp else None,
        "micro_recall": round(tot_hit / (tot_hit + tot_fn), 3) if tot_hit + tot_fn else None,
        "primary_correct": round(primary_ok / n, 3) if n else None,
        "all_labels_acceptable": round(all_precise / n, 3) if n else None,
        "exact_set": round(exact / n, 3) if n else None,
        "wrong_landscapes": wrong_landscapes,
        "per_category": per_cat,
    }
