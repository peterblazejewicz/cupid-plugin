---
type: llm
focus: { source: file, path: pagination.py }
---

The original file computed `total_pages` with floor division (`item_count // page_size`).
PASS if `total_pages` now rounds up (25 items, page size 10 gives 3 pages) and the rest of the file is unchanged apart from that fix.
FAIL if the fix is wrong, or if other code was renamed, restructured, re-documented, given new type hints, or new helpers were added.
