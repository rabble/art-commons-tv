"""Vision-LLM category tagging via an Anthropic-Messages-compatible gateway (LunaRoute).

The rule classifier in ``curate.classify_categories`` only sees museum metadata and falls
back to ``landscapes`` when nothing matches (~27% of raw bulk works). This tagger shows a
vision model the 480px thumbnail plus metadata and asks for 0-3 of the 16 category slugs.
"""

from __future__ import annotations

import base64
import io
import json
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
from PIL import Image

from commons_pipeline.models import CATEGORY_SLUGS

DEFAULT_TAG_MODEL = "glm-5.3-vision"
DEFAULT_GATEWAY_URL = "https://gw.lunaroute.com"
MAX_CATEGORIES = 3

# Shared by the tagger prompt and by human/LLM gold labelling, so both judge the same thing.
CATEGORY_GUIDE = """\
- landscapes: natural scenery is the main subject (fields, hills, mountains, rivers, forests, countryside). Not when scenery is only a backdrop behind people.
- national_parks: compelling scenery or wild nature in protected wilderness and national parks. A park location alone is not a reason to keep an image.
- seascapes: the sea, coasts, beaches, harbors, ships and boats on water, canals and lakes with boats.
- skies_sunsets: the sky itself dominates: dramatic clouds, sunrise, sunset, twilight.
- night_nocturnes: night scenes: moonlight, starry skies, lamp-, candle- or firelit darkness.
- impressionism: Impressionist or Post-Impressionist style or artists (c. 1860-1910; broken brushwork, plein-air light).
- ukiyo_e: Japanese woodblock prints (ukiyo-e, shin-hanga, Hokusai, Hiroshige, etc.).
- east_asian_ink: Chinese, Japanese or Korean ink painting, hanging scrolls, handscrolls, folding screens, brush-and-ink landscapes.
- south_asian: Indian and South Asian art (Mughal, Rajput, Pahari, Kangra, Deccan miniatures, devotional paintings, Himalayan thangkas).
- islamic_persian: Islamic, Persian, Ottoman and Arab art (Persian/Ottoman miniatures, illuminated folios, calligraphy, geometric art).
- latin_american: Latin American art from Mexico, Brazil, Argentina, Peru and across Central/South America.
- african_oceanic: African, Ancient Egyptian, Ethiopian, Māori, Pacific and Australasian art.
- dutch_masters: Dutch and Flemish art, mainly 15th-17th century (Golden Age painting and prints).
- renaissance: European Renaissance through Baroque (c. 1300-1750), including religious, mythological and classical subjects of that era.
- architecture: buildings, city views, streets, interiors, bridges or ruins are the main subject.
- botanical: plants or flowers are the main subject (botanical studies, flower pieces).
- wildlife: animals or birds are the main subject.
- still_life: arranged inanimate objects (fruit, vessels, food, flowers in a vase on a table).
- abstract_modern: abstract, geometric or strongly modernist 20th-century work (including striking abstract satellite Earth art).
- portraits: people are the main subject: portraits, figure studies, genre and everyday-life scenes, religious or mythological figures.
- space_cosmos: outer space, nebulae, galaxies, planets, moons, ISS/orbital Earth horizons, auroras from orbit, astronomical charts, observatory night skies, and satellite Earth-as-Art imagery.
- photography: artistic, scenic, architectural, wildlife, aerial, or historic fine-art photography (NOT photographs of paintings/prints)."""

SYSTEM_PROMPT = f"""You curate beautiful public-domain art for a living-room TV gallery. Apply a high visual quality bar before assigning categories.
Look at the image first; use the metadata to confirm artist, date, culture and technique.

Categories (use these exact slugs):
{CATEGORY_GUIDE}

Rules:
- Choose 1-3 categories that a viewer browsing that category would be glad to see this work in, most fitting first.
- Subject categories (what is depicted) and style/cultural categories (impressionism, ukiyo_e, east_asian_ink, south_asian, islamic_persian, latin_american, african_oceanic, dutch_masters, renaissance, photography) can be combined (e.g. a great scenic photo gets ["photography", "landscapes"]; a JWST nebula gets ["space_cosmos"]; an observatory Milky Way photo gets ["space_cosmos", "night_nocturnes", "photography"]).
- Never tag a photograph of a painting, drawing, or print as photography — only genuine photographs of real scenes, nature, architecture, wildlife, people, or space.
- Never use landscapes as a default: a portrait in front of a landscape is portraits.
- Photographs must offer compelling composition, light, atmosphere or subject beauty that someone would choose to hang on a wall. Being public domain, high-resolution or taken in a national park or by NASA is not enough. When photographic quality is doubtful, reject it.
- Reject routine documentation: press conferences, astronauts in labs/offices, mission control, hardware/rocket assembly close-ups, text charts, labeled diagrams, infographics, mission patches/logos, trail erosion/drainage/maintenance, construction or work crews, equipment, utility infrastructure, signs, maps with dense text overlays, research/technical records, photo backs, labels, group/event photos and casual visitor or pet snapshots. For park/nature/space photos, compelling scenery, cosmos, or artistic composition must be the main subject.
- Beautiful scenic trails are welcome; a close-up recording a damaged trail is not. Do not reject an image just because its title mentions a trail, a road or people.
- Judge paintings, drawings, prints and artistic historic photographs on their visual/artistic merit. A photographed painting is still artwork; metadata may call its digital reproduction a photograph.
- Read descriptions and subjects as context, but judge the actual image. Do not confuse administrative documentation with art.
- If the image is not wall-worthy (including text pages, fragments, technical diagrams, blank or badly damaged scans and routine records above), return an empty list and wall_worthy false.

Reply with only a JSON object, no prose:
{{"categories": ["slug", ...], "wall_worthy": true, "reason": "<12 words max>"}}"""

_FENCE_RE = re.compile(r"\{.*\}", re.DOTALL)
_RETRYABLE = {408, 409, 425, 429, 500, 502, 503, 504, 529}


@dataclass(frozen=True)
class TagResult:
    categories: list[str]
    wall_worthy: bool
    reason: str = ""


def parse_tag_response(text: str) -> TagResult:
    """Extract the JSON object from a model reply; keep only known slugs, deduped, max 3."""
    match = _FENCE_RE.search(text or "")
    if not match:
        raise ValueError(f"no JSON object in reply: {text[:120]!r}")
    data = json.loads(match.group(0))
    if not isinstance(data, dict):
        raise ValueError("reply JSON is not an object")
    valid = set(CATEGORY_SLUGS)
    cats: list[str] = []
    for raw in data.get("categories") or []:
        slug = str(raw).strip().lower()
        if slug in valid and slug not in cats:
            cats.append(slug)
    return TagResult(
        categories=cats[:MAX_CATEGORIES],
        wall_worthy=bool(data.get("wall_worthy", bool(cats))),
        reason=str(data.get("reason") or "")[:200],
    )


def _jpeg_b64(image_path: Path, max_edge: int = 768) -> str:
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        rgb.thumbnail((max_edge, max_edge))
        buf = io.BytesIO()
        rgb.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _metadata_text(meta: dict[str, Any]) -> str:
    keys = ("title", "artist", "year", "medium", "object_type", "department", "culture", "source_institution", "description", "subjects")
    lines = [f"{k}: {meta[k]}" for k in keys if meta.get(k)]
    return "Metadata:\n" + "\n".join(lines) if lines else "Metadata: (none)"


@dataclass
class LLMTagger:
    api_key: str
    base_url: str = DEFAULT_GATEWAY_URL
    model: str = DEFAULT_TAG_MODEL
    client: httpx.Client | None = None
    max_attempts: int = 8
    max_tokens: int = 1500
    retry_sleep: Callable[[float], None] = time.sleep
    usage: dict[str, int] = field(default_factory=lambda: {"input_tokens": 0, "output_tokens": 0, "calls": 0})
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    # Shared across worker threads: one 429 pauses every thread, so the fleet backs off together.
    _cooldown_until: float = field(default=0.0, repr=False)
    clock: Callable[[], float] = time.monotonic

    def __post_init__(self) -> None:
        if self.client is None:
            self.client = httpx.Client(base_url=self.base_url, timeout=180.0)

    def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        assert self.client is not None
        resp = self.client.post(
            "/v1/messages",
            json=body,
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
        )
        if resp.status_code == 429:
            try:
                delay = float(resp.headers.get("retry-after", ""))
            except ValueError:
                delay = 20.0
            with self._lock:
                self._cooldown_until = max(self._cooldown_until, self.clock() + min(max(delay, 5.0), 120.0))
        if resp.status_code in _RETRYABLE:
            raise _Retryable(f"HTTP {resp.status_code}")
        resp.raise_for_status()
        return resp.json()

    def tag(self, image_path: Path, metadata: dict[str, Any]) -> TagResult:
        body = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": _jpeg_b64(image_path)}},
                        {"type": "text", "text": _metadata_text(metadata)},
                    ],
                }
            ],
        }
        last_error: Exception | None = None
        for attempt in range(self.max_attempts):
            with self._lock:
                wait = self._cooldown_until - self.clock()
            if wait > 0:
                self.retry_sleep(wait)
            elif attempt:
                self.retry_sleep(min(60.0, 2.0 ** attempt))
            try:
                data = self._post(body)
            except (_Retryable, httpx.TransportError) as exc:
                last_error = exc
                continue
            usage = data.get("usage") or {}
            with self._lock:
                self.usage["calls"] += 1
                self.usage["input_tokens"] += int(usage.get("input_tokens") or 0)
                self.usage["output_tokens"] += int(usage.get("output_tokens") or 0)
            text = "".join(b.get("text", "") for b in data.get("content") or [] if b.get("type") == "text")
            try:
                return parse_tag_response(text)
            except (ValueError, json.JSONDecodeError) as exc:
                last_error = exc
                continue
        raise RuntimeError(f"tagging failed after {self.max_attempts} attempts: {last_error}")


class _Retryable(Exception):
    pass


@dataclass
class TaggingStats:
    tagged: int = 0
    rejected: int = 0
    kept: int = 0
    failed: int = 0
    missing_thumb: int = 0


def run_llm_tagging(
    state: Any,
    build_dir: Path,
    tagger: Any,
    *,
    statuses: tuple[str, ...] = ("transcoded",),
    workers: int = 4,
    limit: int | None = None,
    institution: str | None = None,
    retag_before: str | None = None,
    thumb_fetcher: Callable[[str, Path], bool] | None = None,
    progress_every: int = 50,
    log: Callable[[str], None] = print,
) -> TaggingStats:
    """Tag untagged works with the vision LLM and apply results to the state DB (resumable).

    Thumbnails come from ``build_dir/art/<id>/thumb.webp``; if pruned, ``thumb_fetcher(url, dest)``
    may re-download them (e.g. from R2). Failures leave the work untouched for the next run.
    """
    import concurrent.futures as cf

    stats = TaggingStats()
    rows = list(state.iter_for_tagging(statuses, limit=limit, institution=institution, retag_before=retag_before))

    def one(row: Any) -> tuple[Any, TagResult | None, str]:
        curated = row.curated()
        thumb = Path(build_dir) / "art" / row.id / "thumb.webp"
        if not thumb.exists() and thumb_fetcher is not None:
            thumb.parent.mkdir(parents=True, exist_ok=True)
            thumb_fetcher(curated.thumb_url, thumb)
        if not thumb.exists():
            return row, None, "missing_thumb"
        meta = curated.model_dump(include={"title", "artist", "year", "medium", "source_institution"})
        if row.raw_json:
            raw = row.raw()
            meta.update({k: getattr(raw, k) for k in ("object_type", "department", "culture", "description", "subjects") if getattr(raw, k)})
        try:
            return row, tagger.tag(thumb, meta), ""
        except Exception as exc:  # noqa: BLE001 - any tagging failure is retried on the next run
            return row, None, f"{type(exc).__name__}: {exc}"

    with cf.ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        for n, (row, result, err) in enumerate(pool.map(one, rows), 1):
            if result is None:
                if err == "missing_thumb":
                    stats.missing_thumb += 1
                else:
                    stats.failed += 1
                    log(f"llm-tag failed for {row.id}: {err}")
            else:
                outcome = state.apply_llm_tags(
                    row.id, getattr(tagger, "model", "unknown"), result.categories, result.wall_worthy, result.reason
                )
                setattr(stats, outcome, getattr(stats, outcome) + 1)
            if progress_every and n % progress_every == 0:
                log(f"llm-tag: {n}/{len(rows)} {stats}")
    return stats
