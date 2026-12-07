from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from PIL import Image

from commons_pipeline.llm_tag import CATEGORY_GUIDE, LLMTagger, TagResult, parse_tag_response
from commons_pipeline.models import CATEGORY_SLUGS


def _thumb(tmp_path: Path) -> Path:
    path = tmp_path / "thumb.webp"
    Image.new("RGB", (480, 320), (30, 60, 90)).save(path, "WEBP")
    return path


def test_guide_covers_every_category_slug() -> None:
    for slug in CATEGORY_SLUGS:
        assert f"- {slug}:" in CATEGORY_GUIDE


def test_parse_accepts_fenced_json_and_drops_unknown_slugs() -> None:
    text = 'Sure!\n```json\n{"categories": ["portraits", "boxing", "renaissance", "portraits"], "wall_worthy": true, "reason": "Saint"}\n```'
    result = parse_tag_response(text)
    assert result == TagResult(categories=["portraits", "renaissance"], wall_worthy=True, reason="Saint")


def test_parse_caps_at_three_categories() -> None:
    text = json.dumps({"categories": ["landscapes", "seascapes", "skies_sunsets", "impressionism"], "wall_worthy": True})
    assert parse_tag_response(text).categories == ["landscapes", "seascapes", "skies_sunsets"]


def test_parse_rejects_non_json() -> None:
    with pytest.raises(ValueError):
        parse_tag_response("I think this is a landscape.")


def _gateway(responses: list[httpx.Response], seen: list[dict]) -> httpx.Client:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        assert request.url.path == "/v1/messages"
        assert request.headers["x-api-key"] == "lr_test"
        return responses.pop(0)

    return httpx.Client(base_url="https://gw.example", transport=httpx.MockTransport(handler))


def _message(text: str) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "model": "glm-5.3",
            "stop_reason": "end_turn",
            "content": [{"type": "thinking", "thinking": "hmm"}, {"type": "text", "text": text}],
            "usage": {"input_tokens": 300, "output_tokens": 80},
        },
    )


def test_tagger_sends_image_and_metadata_and_parses(tmp_path: Path) -> None:
    seen: list[dict] = []
    client = _gateway([_message('{"categories": ["portraits"], "wall_worthy": true, "reason": "boxers"}')], seen)
    tagger = LLMTagger(api_key="lr_test", base_url="https://gw.example", client=client, retry_sleep=lambda _s: None)
    result = tagger.tag(_thumb(tmp_path), {"title": "Stag at Sharkey's", "medium": "oil on canvas"})
    assert result.categories == ["portraits"]
    content = seen[0]["messages"][0]["content"]
    assert content[0]["type"] == "image" and content[0]["source"]["media_type"] == "image/jpeg"
    assert "Stag at Sharkey's" in content[1]["text"]
    assert seen[0]["model"] == "glm-5.3-vision"
    assert tagger.usage == {"input_tokens": 300, "output_tokens": 80, "calls": 1}


def test_tagger_retries_bad_json_then_5xx(tmp_path: Path) -> None:
    seen: list[dict] = []
    client = _gateway(
        [
            _message("not json at all"),
            httpx.Response(503, json={"error": "busy"}),
            _message('{"categories": ["seascapes"], "wall_worthy": true}'),
        ],
        seen,
    )
    tagger = LLMTagger(api_key="lr_test", base_url="https://gw.example", client=client, retry_sleep=lambda _s: None)
    assert tagger.tag(_thumb(tmp_path), {"title": "Harbor"}).categories == ["seascapes"]
    assert len(seen) == 3


def test_tagger_gives_up_after_max_attempts(tmp_path: Path) -> None:
    client = _gateway([httpx.Response(500) for _ in range(3)], [])
    tagger = LLMTagger(
        api_key="lr_test", base_url="https://gw.example", client=client, max_attempts=3, retry_sleep=lambda _s: None
    )
    with pytest.raises(RuntimeError):
        tagger.tag(_thumb(tmp_path), {"title": "x"})


# -- state integration + runner -------------------------------------------------------

from commons_pipeline.llm_tag import run_llm_tagging  # noqa: E402
from commons_pipeline.state import StateDB  # noqa: E402
from test_state import _curated, _raw  # noqa: E402


@pytest.fixture()
def state(tmp_path: Path):
    db = StateDB(tmp_path / "s.sqlite")
    yield db
    db.close()


class FakeTagger:
    model = "fake-vision"

    def __init__(self, results: dict[str, TagResult | Exception]) -> None:
        self.results = results
        self.calls: list[str] = []

    def tag(self, image_path: Path, metadata: dict) -> TagResult:
        self.calls.append(metadata["title"])
        outcome = self.results[metadata["title"]]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def _built(state: StateDB, build_dir: Path, id_: str) -> None:
    state.upsert_discovered(_raw(id_))
    state.mark_transcoded(id_, _curated(id_, title=id_, categories=["landscapes"]), "d", "t")
    thumb = build_dir / "art" / id_ / "thumb.webp"
    thumb.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (48, 32)).save(thumb, "WEBP")


def test_run_llm_tagging_rewrites_categories_rejects_and_resumes(tmp_path: Path, state: StateDB) -> None:
    build = tmp_path / "build"
    for id_ in ("nga-1", "nga-2", "nga-3", "nga-4"):
        _built(state, build, id_)
    tagger = FakeTagger({
        "nga-1": TagResult(["portraits", "renaissance"], True, "saint"),
        "nga-2": TagResult([], False, "text page"),
        "nga-3": RuntimeError("gateway down"),
        "nga-4": TagResult(["seascapes"], True, "harbor"),
    })
    stats = run_llm_tagging(state, build, tagger, workers=2)
    assert (stats.tagged, stats.rejected, stats.failed) == (2, 1, 1)
    assert state.get("nga-1").curated().categories == ["portraits", "renaissance"]
    assert state.get("nga-2").status == "rejected"
    assert state.get("nga-3").status == "transcoded"  # untouched, retried next run
    assert state.llm_tag_for("nga-1")["model"] == "fake-vision"

    tagger.results["nga-3"] = TagResult(["architecture"], True, "")
    tagger.calls.clear()
    stats = run_llm_tagging(state, build, tagger, workers=2)
    assert tagger.calls == ["nga-3"] and stats.tagged == 1
    assert state.get("nga-3").curated().categories == ["architecture"]


def test_llm_tags_requeue_already_synced_works_for_d1(tmp_path: Path, state: StateDB) -> None:
    build = tmp_path / "build"
    _built(state, build, "nga-9")
    state.mark_uploaded(["nga-9"])
    state.mark_d1_synced(["nga-9"])
    state.mark_d1_synced(["nga-9"], target="local")
    run_llm_tagging(state, build, FakeTagger({"nga-9": TagResult(["portraits"], True)}), statuses=("d1_synced",))
    row = state.get("nga-9")
    assert row.curated().categories == ["portraits"]
    assert row.d1_synced == 0 and row.d1_local_synced == 0


def test_sync_requires_llm_tags_when_asked(tmp_path: Path, state: StateDB) -> None:
    build = tmp_path / "build"
    for id_ in ("nga-1", "nga-2"):
        _built(state, build, id_)
    run_llm_tagging(state, build, FakeTagger({"nga-1": TagResult(["portraits"], True), "nga-2": RuntimeError("x")}))
    ids = [r.id for r in state.iter_pending_d1(target="local", include_unuploaded=True, require_llm_tags=True)]
    assert ids == ["nga-1"]


def test_429_sets_a_shared_cooldown_honouring_retry_after(tmp_path: Path) -> None:
    now = [100.0]
    sleeps: list[float] = []

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        now[0] += seconds

    client = _gateway(
        [httpx.Response(429, headers={"retry-after": "30"}), _message('{"categories": ["wildlife"], "wall_worthy": true}')],
        [],
    )
    tagger = LLMTagger(api_key="lr_test", base_url="https://gw.example", client=client, retry_sleep=sleep, clock=lambda: now[0])
    assert tagger.tag(_thumb(tmp_path), {"title": "Owl"}).categories == ["wildlife"]
    assert sleeps == [30.0]


def test_runner_shows_photo_description_and_subjects_before_rejecting(tmp_path: Path, state: StateDB) -> None:
    id_ = 'nps-review-1'
    state.upsert_discovered(_raw(id_, 'nps', description='Deep eroded section of trail and exposed drainage', subjects=['Trail maintenance']))
    state.mark_transcoded(id_, _curated(id_, 'nps', title='Forest Trail'), 'd', 't')
    build = tmp_path / 'build'
    thumb = build / 'art' / id_ / 'thumb.webp'
    thumb.parent.mkdir(parents=True)
    Image.new('RGB', (48, 32)).save(thumb, 'WEBP')
    seen = []
    tagger = LLMTagger(api_key='lr_test', client=_gateway([_message('{"categories": [], "wall_worthy": false, "reason": "trail condition record"}')], seen))
    stats = run_llm_tagging(state, build, tagger, institution='nps')
    metadata = seen[0]['messages'][0]['content'][1]['text']
    assert 'Deep eroded section of trail and exposed drainage' in metadata
    assert 'Trail maintenance' in metadata
    assert stats.rejected == 1 and state.get(id_).status == 'rejected'


def test_runner_rechecks_only_old_tags_and_resumes(tmp_path: Path, state: StateDB) -> None:
    build = tmp_path / 'build'
    for id_ in ['nga-1', 'nga-2']:
        _built(state, build, id_)
        state.apply_llm_tags(id_, 'old', ['landscapes'], True, 'old')
    state.conn.execute("UPDATE llm_tags SET tagged_at='2026-01-01T00:00:00Z'")
    state.conn.commit()
    tagger = FakeTagger({'nga-1': TagResult(['seascapes'], True), 'nga-2': TagResult(['botanical'], True)})
    stats = run_llm_tagging(state, build, tagger, institution='nga', retag_before='2026-02-01T00:00:00Z', limit=1)
    assert stats.tagged == 1 and tagger.calls == ['nga-1']
    tagger.calls.clear()
    stats = run_llm_tagging(state, build, tagger, institution='nga', retag_before='2026-02-01T00:00:00Z')
    assert stats.tagged == 1 and tagger.calls == ['nga-2']


def test_recheck_cli_normalizes_timezone_and_rejects_naive_cutoff() -> None:
    from commons_pipeline.cli import build_parser
    parser = build_parser()
    args = parser.parse_args(['llm-tag', '--institution', 'nps', '--retag-before', '2026-02-01T12:00:00+12:00'])
    assert args.institution == 'nps'
    assert args.retag_before == '2026-02-01T00:00:00Z'
    with pytest.raises(SystemExit):
        parser.parse_args(['llm-tag', '--retag-before', '2026-02-01T12:00:00'])
