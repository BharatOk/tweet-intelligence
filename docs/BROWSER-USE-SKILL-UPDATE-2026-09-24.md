# Browser Use Skill Update Evidence — 2026-09-24

## Official source and file replacement

- Repository: `browser-use/browser-use` (public GitHub repository).
- Source commit: `d8110c5ff87ccba887aaa726cdb780f2f84bef8d` (official `main` HEAD checked during this update).
- Raw source: https://raw.githubusercontent.com/browser-use/browser-use/d8110c5ff87ccba887aaa726cdb780f2f84bef8d/skills/browser-use/SKILL.md
- GitHub source page: https://github.com/browser-use/browser-use/blob/d8110c5ff87ccba887aaa726cdb780f2f84bef8d/skills/browser-use/SKILL.md
- Download size: 10,526 bytes.
- Download SHA-256: `58D07219A900116242CE948253BF1D6EBD84D9A5B0743E3E1E5609F0F8296A51`.
- Replaced path: `C:\Users\mohit\.agents\skills\browser-use\SKILL.md`.
- Replaced file SHA-256: `58D07219A900116242CE948253BF1D6EBD84D9A5B0743E3E1E5609F0F8296A51` (exact source match).
- Previous file SHA-256: `F7B318D37B23DB5CA2761096EA9B7CE0AD862250D60235631655B9480E8CE438`.
- Backup: `C:\Users\mohit\AppData\Local\Temp\browser-use-skill-before-20260924.md`.

## CLI discovery

Get-Command browser-use -All resolved these paths in order:

1. `C:\Python314\Scripts\browser-use.exe` — current CLI, browser-harness health-check version `0.1.13`; supports stdin Python and auto-attach.
2. `C:\Users\mohit\.local\bin\browser-use.exe` — stale CLI, help lists legacy `connect`; `--doctor` and `skill show` are unsupported.

The updated executable was already installed and shadowed the old executable through PATH order, so no package installation or upgrade was needed. The official skill documents a stdin Python invocation; local browser connection is initiated automatically by `ensure_daemon()`, with no separate `connect` subcommand.

## Attach result

Ran the documented stdin check exactly once using the modern executable. The Python payload was `print(page_info())`, piped from a PowerShell here-string to `C:\Python314\Scripts\browser-use.exe`.

Before authorization, exact output was: `browser-harness: Chrome is asking "Allow remote debugging?" — click Allow to continue.`

The user replied ready after clicking Allow. I resumed the same waiting process (exec session 52322); I did not launch a second attach. The process then exited with code 1 during `page_info()` because the underlying CDP `Runtime.evaluate` timed out after 5 seconds waiting for the daemon. Thus the Allow prompt was reached, but successful page inspection, profile identity, signed-in X, and extension accessibility remain unverified.

No app action or X run was started. No browser retry was performed after the timeout.

## Repeated-error protocol

The diagnosing-repeated-errors skill was read in full. Its Phase 0 rule states: **“Stop all task execution immediately. Do not retry. Do not tweak. Do not theorize.”** The preceding legacy CLI attempt in this project returned `Error: Unauthorized`; the current attempt passed the Allow prompt but timed out in the subsequent `page_info()` evaluation. I stopped browser operations after this second similar attach-path failure and reported it to the orchestrator for diagnosis.

## Failure comparison and self-audit

| Variable | Earlier legacy attempt | Current documented attempt |
|---|---|---|
| Command | `browser-use --session default connect` | PowerShell stdin Python with payload `print(page_info())` piped to `C:\Python314\Scripts\browser-use.exe` |
| CLI path | `C:\Users\mohit\.local\bin\browser-use.exe` (legacy interface) | `C:\Python314\Scripts\browser-use.exe` (stdin-Python interface) |
| Permission sequence | Returned immediately | Displayed Chrome Allow prompt; user clicked Allow; same process resumed |
| Exact failure | `Error: Unauthorized` | `browser_harness.helpers._IPCResponseTimeout: Runtime.evaluate timed out after 5s waiting for the daemon`; final exception: `RuntimeError: Runtime.evaluate timed out; expression: JSON.stringify({url:location.href,title:document.title,w:innerWidth,h:innerHeight,sx:scrollX,sy:scrollY,pw:document.documentElement.scrollWidth,ph:document.d...` |
| Expected / actual | Expected attachment; no attachment was reported | Expected `page_info()` to return attached tab data; authorization prompt was reached but the follow-up CDP evaluation timed out |

The current command follows the official skill's browser-use-with-stdin-Python workflow (`print(page_info())`). The shell syntax is PowerShell's here-string pipeline rather than the Bash heredoc printed in the skill, and the executable was explicitly named to ensure PATH selected the modern CLI. This is a shell-syntax/path-resolution adaptation; the Python payload and automatic-attach behavior match the documented method. The user authorized the prompt by clicking Allow. No subsequent browser interaction command was run.

## Working reference and diagnostic proposal (not executed)

Official working reference: the pinned GitHub SKILL.md Usage section shows stdin Python with `print(page_info())`; it says the daemon auto-starts and attaches, and that `run.py` calls `ensure_daemon()` before executing the payload. It also directs agents to run `browser-use --doctor` when the daemon cannot connect. In an earlier successful project browser-use session, the signed-in Brave browser was visible through the default CDP session with X and the Tweet Intelligence extension Overview tab. The exact successful command is not available in the current task record.

Highest-confidence hypothesis: after the user approved Chrome, the current CLI's daemon/IPC became unresponsive before CDP evaluation returned. Falsifiable atomic test proposal (not run): invoke only the documented modern CLI doctor once and inspect whether it reports a live daemon and active browser connection; if it does, the hypothesis that daemon/IPC is unavailable is falsified and the next diagnosis should focus on the CDP page evaluation.

Per diagnosing-repeated-errors Phase 0, after the old Unauthorized and current timeout: **“Stop all task execution immediately. Do not retry. Do not tweak. Do not theorize.”** Browser action remains paused pending orchestrator review of the diagnostic proposal.

## One authorized doctor diagnostic after the timeout

Command, run once on the current CLI: `& 'C:\Python314\Scripts\browser-use.exe' --doctor`.

Exact diagnostic output:

```text
browser-harness doctor
  platform          Windows 11
  python            3.14.3
  version           0.1.13 (pypi)
  latest release    0.1.13
  [ok  ] chrome running
  [ok  ] daemon alive
  [ok  ] active browser connections — 1
        default — active page: https://clearspot.ai/ [page title and unrelated query omitted]
  [FAIL] Browser Use cloud auth — optional: browser-harness auth login
```

The check disproves the narrow hypothesis that the browser-use daemon was simply down: doctor reports the daemon alive and one active browser connection. It does not explain why the prior `page_info()` Runtime.evaluate timed out, nor does it establish that the active connection is the user's intended signed-in X/extension profile. The optional cloud-auth failure is unrelated to local Chrome attachment. Root cause remains inconclusive. At the point of this diagnostic, no attach, page inspection, tab listing, or app interaction had been attempted after it. A later orchestrator-authorized read-only tab inventory is recorded below; it did not include navigation or app interaction.

## Authorized read-only tab inventory

After the daemon diagnostic, the orchestrator authorized exactly one modern CLI stdin-Python call with payload `print(list_tabs())`. It completed successfully and returned 27 browser targets. No `page_info()`, `switch_tab()`, `new_tab()`, navigation, or app click was issued in this packet.

Relevant rows from the inventory (unrelated page titles and URLs omitted):

| Target ID | Title | URL |
|---|---|---|
| `D742F66C092D0DEAA3C62D8EEB8194A4` | `(2) Home / X` | `https://x.com/home` |
| `CA32CE166380C61FC1FE1BB6FB6508DF` | `Tweet Intelligence - Management & Library` | `chrome-extension://jfifbdkieikenoclifikagoibdekehpf/app.html#/library` |
| `D7EEBF6B920D29417DA8A9B76F88C120` | `Extensions` | `chrome://extensions/` |

This establishes that the current default browser connection exposes an X Home tab and the Tweet Intelligence extension app in the same inventory; the extension tab is on `#/library`, not Overview. The X title is evidence of a Home view, but this inventory does not identify the account handle, so the signed-in account itself remains unverified. The inventory confirms that the unrelated Clearspot pages seen in the doctor output were not the only tabs in the attached profile. No unrelated browsing titles or URLs are retained here.

## One authorized accessibility-tree diagnostic

The orchestrator authorized one stdin-Python call against the existing modern default daemon and already selected X target. The payload called the documented `cdp("Accessibility.getFullAXTree")` helper once, then filtered node role/name pairs for Home, Profile, Account, or `@` labels. It did not call `page_info()` or `js`, navigate, reattach, or click the app.

The PowerShell command used the modern executable `C:\Python314\Scripts\browser-use.exe`; its stdin payload began `nodes = cdp("Accessibility.getFullAXTree")["nodes"]` and ended by printing only `node_count` and up to 30 matching labels. No accessibility nodes were returned.

Exact exception result:

- `TimeoutError: timed out`
- `browser_harness.helpers._IPCResponseTimeout: Accessibility.getFullAXTree timed out after 5s waiting for the daemon`

This falsifies the narrower prediction that only `page_info()`/Runtime.evaluate is failing: a distinct documented accessibility CDP request also timed out. Earlier evidence still shows the daemon alive and `list_tabs()` successful, so this does not establish a completely dead daemon or a root cause; the problem is now observed across target-specific page_info and accessibility CDP requests. No retry was made. Stop browser work pending orchestrator diagnosis.

Exact invocation details:

- The wrapper opened a PowerShell literal here-string with `@'`, streamed the payload below to `C:\Python314\Scripts\browser-use.exe`, then closed it with `'@ | & 'C:\Python314\Scripts\browser-use.exe'`.
- Exact stdin Python payload:

```python
nodes = cdp("Accessibility.getFullAXTree")["nodes"]
hits = []
for node in nodes:
    role = (node.get("role") or {}).get("value", "")
    name = (node.get("name") or {}).get("value", "")
    if any(term in name.lower() for term in ("home", "profile", "account")) or name.startswith("@"):
        hits.append({"role": role, "name": name[:100]})
print({"node_count": len(nodes), "matching_nodes": hits[:30]})
```
