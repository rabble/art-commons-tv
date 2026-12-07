from __future__ import annotations

from pathlib import Path

import pytest

from commons_pipeline.balance import BalanceItem, balanced_pick, select_for_build, select_for_publish
from commons_pipeline.curate import match_category_rules
from commons_pipeline.state import StateDB
from test_state import _curated, _raw


def _items(cat: str, inst: str, n: int, start: int = 0) -> list[BalanceItem]:
    return [BalanceItem(id=f"{inst}-{cat}-{i}", institution=inst, category=cat, order=start + i) for i in range(n)]


def test_balanced_pick_fills_the_emptiest_category_first() -> None:
    items = _items("portraits", "nga", 50) + _items("ukiyo_e", "aic", 3) + _items("botanical", "met", 10)
    picked = balanced_pick(items, target=12)
    counts = {c: sum(1 for i in picked if c in i) for c in ("portraits", "ukiyo_e", "botanical")}
    assert counts == {"portraits": 5, "ukiyo_e": 3, "botanical": 4} or counts == {"portraits": 4, "ukiyo_e": 3, "botanical": 5}
    assert len(picked) == 12


def test_balanced_pick_counts_existing_live_works() -> None:
    items = _items("portraits", "nga", 10) + _items("seascapes", "cma", 10)
    picked = balanced_pick(items, target=6, existing={"portraits": 4})
    assert sum(1 for i in picked if "seascapes" in i) == 5
    assert sum(1 for i in picked if "portraits" in i) == 1


def test_balanced_pick_interleaves_institutions_within_a_category() -> None:
    items = _items("portraits", "nga", 10) + _items("portraits", "met", 10)
    picked = balanced_pick(items, target=4)
    assert sorted(p.split("-")[0] for p in picked) == ["met", "met", "nga", "nga"]


def test_balanced_pick_stops_when_exhausted() -> None:
    assert len(balanced_pick(_items("wildlife", "aic", 3), target=10)) == 3


def test_match_category_rules_has_no_landscape_fallback() -> None:
    assert match_category_rules(_raw("cma-1", title="Stag at Sharkey's", medium="oil on canvas")) == []
    assert "ukiyo_e" in match_category_rules(_raw("aic-1", title="Red Fuji", medium="color woodblock print"))


@pytest.fixture()
def state(tmp_path: Path):
    db = StateDB(tmp_path / "s.sqlite")
    yield db
    db.close()


def test_select_for_build_defers_the_rest_and_can_revive(state: StateDB) -> None:
    for i in range(6):
        state.upsert_discovered(_raw(f"nga-{i}", title=f"Saint {i} with donor", medium="tempera on panel"))
    for i in range(2):
        state.upsert_discovered(_raw(f"aic-{i}", title=f"Fuji {i}", medium="color woodblock print"))
    result = select_for_build(state, target=4)
    assert result.selected == 4 and result.deferred == 4
    statuses = {r.id: r.status for r in state.iter_by_status("discovered")}
    assert {"aic-0", "aic-1"} <= set(statuses)  # the rare ukiyo-e bucket is fully built
    # A later, larger run re-considers deferred works.
    result = select_for_build(state, target=8)
    assert result.selected == 8 and result.deferred == 0


def _tagged(state: StateDB, id_: str, cats: list[str], inst: str = "nga") -> None:
    state.upsert_discovered(_raw(id_, inst=inst))
    state.mark_transcoded(id_, _curated(id_, inst=inst), "d", "t")
    state.apply_llm_tags(id_, "m", cats, True, "")


def test_select_for_publish_balances_on_llm_categories(state: StateDB) -> None:
    for i in range(8):
        _tagged(state, f"nga-p{i}", ["portraits", "renaissance"])
    for i in range(2):
        _tagged(state, f"cma-s{i}", ["seascapes"], inst="cma")
    state.upsert_discovered(_raw("nga-untagged"))
    state.mark_transcoded("nga-untagged", _curated("nga-untagged"), "d", "t")
    result = select_for_publish(state, target=5)
    assert result.selected == 5 and result.deferred == 5
    pending = {r.id for r in state.iter_pending_upload(require_llm_tags=True)}
    assert {"cma-s0", "cma-s1"} <= pending and len(pending) == 5
    assert "nga-untagged" not in pending  # untagged works are never published
    assert state.get("nga-untagged").status == "transcoded"
