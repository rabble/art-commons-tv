from __future__ import annotations

from commons_pipeline.tag_eval import score

GOLD = {
    "a": {"categories": ["portraits"], "acceptable_extra": ["renaissance"]},
    "b": {"categories": ["seascapes", "skies_sunsets"]},
    "c": {"categories": [], "wall_worthy": False},
}


def test_perfect_predictions_score_one() -> None:
    s = score({"a": ["portraits"], "b": ["seascapes", "skies_sunsets"], "c": []}, GOLD)
    assert s["micro_precision"] == 1.0 and s["micro_recall"] == 1.0
    assert s["primary_correct"] == 1.0 and s["exact_set"] == 1.0 and s["wrong_landscapes"] == 0


def test_acceptable_extra_is_not_penalised_but_wrong_landscapes_counted() -> None:
    s = score({"a": ["portraits", "renaissance"], "b": ["landscapes", "seascapes"], "c": []}, GOLD)
    assert s["per_category"]["renaissance"]["precision"] == 1.0
    assert s["wrong_landscapes"] == 1
    assert s["primary_correct"] == round(2 / 3, 3)
    assert s["micro_recall"] == round(2 / 3, 3)  # portraits + seascapes of 3 required


def test_missing_predictions_are_skipped() -> None:
    assert score({"a": ["portraits"]}, GOLD)["n"] == 1
