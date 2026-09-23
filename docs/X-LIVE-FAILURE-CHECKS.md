# X Live Failure Checks

Evidence record for the existing X collection run. The run and X tab were left untouched.

## Observed run failure

| Gate | Status | Evidence |
|---|---|---|
| Active run makes progress and reaches a terminal state | FAIL — no measurable progress during observation | Run `run_20260923_064531_6cd6b8` began at `2026-09-23T12:15:31.726033+05:30`. At `12:24:44.142890+05:30`, `/v1/status` still reported `status=running`, `items_total=0`, `items_saved=0`, `items_updated=0`, `items_failed=0`; X source `items_count=56`, `errors=[]`; counters `new_saved=84`, `need_attention=14`, `pending=0`; `unresolved_error_count=14`. Core remained available, storage `ok`, DB `connected`. This establishes a prolonged no-progress run, not its cause. |

Browser-use read-only screenshots from the existing X Home tab:

- 12:23:38 +05:30: [snapshot](evidence/x-run-20260923-064531/snapshot-122338.png), SHA-256 `105DCD2CA2FAEF5B07431352AB697D6D6A94B8A5116356068D0B329D0EF089DA`.
- 12:23:46 +05:30: [snapshot](evidence/x-run-20260923-064531/snapshot-122346.png), SHA-256 `C199FE58101CAF375027C35886F4CBAD8C8A795067A6B7CDD738A966C4DC74CA`.
- 12:23:56 +05:30: [snapshot](evidence/x-run-20260923-064531/snapshot-122356.png), SHA-256 `37855439322131B2D3D79DED0DA19DFA0F745FDBD138D0795A8AA67123C2D8CB`.

Across the screenshots, the X Home feed showed `Show 56 posts` and the same visible posts. A video frame advanced. No error banner or modal was visible. DOM text extraction failed because browser-use output contained characters not encodable by the shell's CP1252 console. No X control was clicked. These screenshots are observational evidence only; they do not establish tweet enumeration or collection progress.

## Required live gates

| Gate | Status | Evidence still required |
|---|---|---|
| Enumerate tweet DOM items and identify full versus truncated text | NOTRUN | Live X DOM evidence tied to the active collection tab. |
| Expand every relevant “Show more” item and verify complete text | NOTRUN | Before/after text for each truncated item. |
| Open thread indicators and verify thread navigation/full content | NOTRUN | Live thread contents and stable item identity. |
| Use browser Back and verify return/recovery without losing position | NOTRUN | Before/after URL, selected item, and visible timeline position. |
| Verify last-saved checkpoint and stop boundary | NOTRUN | Exact saved item identity and confirmation that collection stops at that boundary. |
| Verify outbox delivery and persistence through the core API | NOTRUN | Matching submitted batch and committed server result; status `pending=0` alone is insufficient. |
| Verify saved rows remain available after core restart | NOTRUN | Same real item identity before and after restart through supported API; no restart was performed. |
| Verify run reaches a terminal outcome with saved/failed counts and stop reason | NOTRUN | Final run status and counts; the observed run was still active. |
