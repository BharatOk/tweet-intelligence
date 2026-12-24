# Later Suggestions — Ring 3 Parking Lot (DO NOT EXECUTE IN AUDIT LOOPS)

Per the **3-Ring Deliverable Boundary Contract** in `context/AUDIT_LOOP_PROTOCOL.md` and `ACTIVE_PLAN.md §0`, every unrequested adjacent deliverable, standalone proof-narrative expansion, or synthetic proof-harness meta-gate is hard-fenced here so 100% of audit-loop compute stays inside **Ring 1 (Core Tweet Intelligence Engine)** and **Ring 2 (Embedded End-Goal Levers inside Ring 1)**.

## Parked Ring-3 Items

1. **Further `scripts/agent_loop_check.py` synthetic meta-gates & doc-header regex chases (`83,907 B / 64 gates` frozen; measured after Loop 26 header_freshness broadening — 83,226 B was the pre-broadening size):** Do not add new synthetic lock/busy-window/header-regex meta-gates unless directly required to catch an empirically proven Ring 1 production failure mode.
2. **Further expansions of `docs/real_gtm_session_proof.md`:** Working 4-platform baseline + CLI verification command + 3-step reasoning trace is complete and frozen; no decorative narrative expansions.
3. **LLM-as-a-judge eval pipeline inside `--bharat-proof`:** Rejected (adds non-deterministic flake, latency, and token waste; deterministic rubric + live empirical retrieval already proves quality).
4. **Standalone Research Web UI / Cloud SaaS rewrite:** Explicitly out of scope (`D-059`: the local MCP server is the product, not a library/web UI).
5. **Automated clean-install OS reboot test harness:** Requires physical Windows host reboot; tracked in Closed Truth Ledger rather than building a VM/hypervisor harness.
6. **P-18 (parked 2026-12-25):** HTTP `/v1/archive/status` route, dashboard expansion, and synthetic meta-gates — Ring 3 adjacent items parked per `bd5205c` Ring-3 fence; do not execute in audit loops.
