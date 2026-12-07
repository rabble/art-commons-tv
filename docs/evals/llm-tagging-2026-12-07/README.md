# LLM category tagging eval (2026-12-07)

**Question:** can a vision LLM categorize bulk-harvested museum works better than the regex rule classifier (`curate.classify_categories`)? The rule classifier falls back to `landscapes` for unmatched works.

## Method
- **Test set:** 99 works freshly harvested and built by the bulk pipeline (AIC 14, CMA 16, Met 20, NGA 20, NPS 10, Rijksmuseum 19). Each has raw museum metadata only, with no curated tags, which matches what the 100k backfill sees.
- **Gold labels (`gold-labels.json`):** a separate Claude agent labelled the set blind. It looked at every 480px thumbnail plus metadata and never saw any classifier or model output. It used the 16-category guide in `pipeline/src/commons_pipeline/llm_tag.py` (`CATEGORY_GUIDE`), and recorded `acceptable_extra` slugs so defensible alternatives aren't penalised.
- **Candidates:**
  - The rule classifier (`eval-preds-rules.json`).
  - `glm-5.3-vision` via LunaRoute (`eval-preds-glm.json`), given the thumbnail plus metadata with `SYSTEM_PROMPT` from `llm_tag.py`.
- **Scoring:** `commons_pipeline.tag_eval.score`. A predicted slug is correct if it is in `categories` or `acceptable_extra`. Recall counts only required `categories`.

## Results (99 works)

| Metric | Rules | GLM-5.3-vision (run 1) | GLM (run 2, via `llm-tag` CLI) |
|---|---|---|---|
| First category acceptable | 62.6% | **98.0%** | **98.0%** |
| Micro precision | 61.0% | **94.2%** | **95.2%** |
| Micro recall | 44.4% | **96.7%** | **94.1%** |
| All predicted labels acceptable | 55.6% | 91.9% | 93.9% |
| Exact label set | 22.2% | 75.8% | 75.8% |
| Wrongly tagged `landscapes` | 32 | **2** | **2** |

- **Wall-worthiness:** GLM agreed with the gold verdict on 97/99. It rejected 4 NPS crew/render photos; gold also rejected two NPS photo backs.
- **Run-to-run stability:** the two runs share the same first category on 85/99 and the identical set on 75/99. Both runs score the same against gold, so the variation is among acceptable alternatives (e.g. portraits vs renaissance for a saint panel).

## Starter catalog cross-check (192/205 scored, 13 lost to HTTP 429)
- **Agreement:** GLM agrees with the existing starter labels on the first category for 82% of works.
- **These labels are not ground truth.** The rule classifier reproduces them exactly for 197/205, because they were tuned with the starter's hand-written tags.
- **Spot checks of the disagreements mostly favour GLM:**
  - Seurat's *La Grande Jatte*: portraits/figures (GLM) vs impressionism + landscapes (starter).
  - Moran's English sea cliffs were tagged `east_asian_ink` by the starter.
  - Mondrian's *Chrysanthemum* got `dutch_masters` only because Mondrian was Dutch.

## Cost and throughput
- **Tokens:** about 980 input and 400 output per work (input is roughly 260 image tokens plus the prompt).
- **Live `llm-tag` run:** 99 works in 519 s with 6 workers, 0 failures. That is about 0.19 works/s, so roughly 6 days for 100k at this concurrency.
- **Rate limits:** 8 workers triggered HTTP 429s. The gateway sends no rate-limit headers, so the tagger backs every worker off together on a 429.

## Reproduce
Thumbnail paths in `eval-items.json` assume the works are built under `pipeline/.cache/bulk-build`.

```bash
cd pipeline
uv run python -c "import json; from commons_pipeline.tag_eval import score; \
  g=json.load(open('../docs/evals/llm-tagging-2026-12-07/gold-labels.json')); \
  p={k:v.get('categories',[]) for k,v in json.load(open('../docs/evals/llm-tagging-2026-12-07/eval-preds-glm.json')).items()}; \
  print(score(p,g))"
```
