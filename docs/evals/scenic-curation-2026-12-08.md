# Scenic photo curation — 2026-12-08

The owner identified trail-work photographs in the gallery. The original starter
collection admitted these through rights/resolution checks; the subsequent vision
prompt also needed a stronger aesthetic standard for photography.

The reviewed correction excludes exactly two routine trail-condition photographs:

| ID | Title | Source description |
| --- | --- | --- |
| nps-1a6fe89e-38ea-4087-b791-b10566984416 | Deer Brook Trail in Acadia National Park, 2016 | Deep eroded section of trail on the lower Deer Brook Trail |
| nps-a0b2fc89-93df-4c0c-b3ad-5c1123269bd7 | Great Meadow Loop at Acadia National Park, 2015 | Eroded section of trail and exposed drainage features |

All 23 other live NPS works were visually reviewed and retained, including scenic
photographs and reproductions of fine art. The shared starter and generated client
copies contain 203 works; retained records are unchanged. No media objects are deleted.

The vision gate now requires compelling composition, light, atmosphere or subject
beauty. It rejects routine maintenance, trail erosion/drainage documentation, work
crews, equipment and casual visitor/pet snapshots. It uses source descriptions and
subjects alongside the image. Scenic paths and photographic reproductions of paintings
remain eligible; there is no blanket title-keyword exclusion.

## Visual controls

Nine real images were visually labelled before running the new prompt. Results
matched all nine labels: reject both trail-condition photos, welding, statue cleaning
and a visitor/pet snapshot; retain the Eagle Lake night sky, lighthouse sunset,
Yosemite painting reproduction and an autumn forest trail. This is a focused regression
check, not a claim of accuracy across the entire collection.

The run used 10,708 input tokens and 2,909 output tokens across nine calls. Local
evidence is in pipeline/.cache/runs/scenic-curation-20261208: live-nps-review.jpg,
quality-cases.json, quality-cases.jpg and quality-results.json. The evaluation set
does not include private user data.

## Re-review and live exclusion

`llm-tag --institution nps --statuses transcoded --retag-before <fixed UTC timestamp>`
rechecks staged park photos. Save the cutoff before starting and reuse it to resume:
completed reviews receive a newer tagged_at and are skipped. Filtering by institution
precedes a limit. Rejected staged works stay outside publication. Already-uploaded
works deliberately need a separate reviewed exclusion; re-tagging alone does not
remove live records.

For the two reviewed live exclusions, preserve a SQLite backup, the exact remote
rows/categories/meta and previous v1 catalog/manifest. Remove their category rows
and artworks from D1, recompute catalog metadata, update only the two R2 catalog
objects, and regenerate the bundled starter. Keep the original media files and
rollback SQL. Mark the local records rejected to keep later exports from restoring
them. Do not use a general pending-media upload to publish this correction: the
larger staged collection is still awaiting release review.

The isolated change passed 122 pipeline tests, four shared catalog tests, 71 Classic
tests and 96 Flutter tests, plus ES2019 checks and official Classic IPK packaging.
Read-only independent review recommended approval with no blocking findings.
The corrected IPK was installed on the physical Classic TV; its runtime reports
203 starter works, neither excluded ID in that bundle, and a loaded artwork image.
Flutter physical testing remains pending LG's app.

## Applied correction

The two exclusions were applied to remote D1 and local pipeline state. Remote counts
are 203 artworks and 23 NPS works, with zero artwork/category rows for either excluded
ID. Public v1 catalog and manifest both contain/count 203, and their SHA-256 matches.
The deployed browser starter also contains 203 works. Cloudflare Worker version
48ae8149-c519-4e19-836a-3364eac3801e serves the correction; its 21 tests passed.

The physical TV was reloaded after the remote correction and displayed artwork with
the 203-work starter and original frame settings. The installed IPK SHA-256 is
2bae688a7fafd0d49aa55ff4fa8683afb90ce505a2593bae694de7d5d78ef4b6.

A background review began with 347 staged NPS works and fixed cutoff
2026-12-07T21:25:21Z. Its resumable status, PID and log are review-status.json,
review.pid and review.log in the local evidence directory. It does not publish new
artworks. Review completion and final retained counts must be read from that status;
this report does not claim the background review has finished.
