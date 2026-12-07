# oracle-pipeline — reference implementation (paper §4, §7)

Fully local two-tier adjudication pipeline over typed parallel decision models (PDMs).

```
raw log window ──▶ Tier 0 rules (~0 ms) ──▶ Tier 1 light PDM, laya-421M (25 ms) ──▶ Tier 2 heavy PDM, Kev-0.8B/4B (tail only)
                                              │ per-question calibrated confidence gate (τ, τ_h)
                                              ▼
                               automate (conf ≥ τ) | confirm (τ_h ≤ conf < τ) | human (conf < τ_h)
```

| file | role |
|---|---|
| `state_builder.py` | window → state: Drain3 templating, key-line extraction, packing (no truncation) |
| `tier0_rules.py` | deterministic rules over the state (credential-stuffing thresholds, tool fingerprints) |
| `tier1_laya.py` | light layer: laya-421M, one forward pass per window; per-question-type temperatures shipped with the checkpoint |
| `tier2_kev.py` | heavy layer: Kev-0.8B/4B behind an OpenAI-compatible local server (re-scores the low-confidence tail); global temperature shipped in the head |
| `gating.py` | per-question gate: `gate(conf, tau, tau_h)` → auto / confirm / human; deployment defaults τ = 0.90, τ_h = 0.70 |
| `run_pipeline.py` | single-window entry point (stdin state file → verdict, route, latency) |
| `run_d1_full.py` | end-to-end run over a suite split (writes sys_accuracy / routing_share / latency / tau_scan JSON) |
| `ui/server.py`, `ui/static/{index,en}.html` | Tier-3 analyst console (bilingual); `ui/ui_runtime.json` holds the live τ / τ_h |
| `logs/audit.jsonl` | append-only audit log of the live range runs (2026-09-28 → 2026-11-18), one record per decision |
| `logs/routing_summary.json` | route counts over the audit log |
| `online.log` | server-side run log of the live deployment |
| `ui/decisions/live-target-*.json` | operator decision snapshots taken on the live range (paper §7 walkthrough) |

Models are the post-trained checkpoints on ModelScope listed in the top-level README; the pipeline never sends data off the host.
