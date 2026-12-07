# ORACLE

Code and data for the paper *"ORACLE: Offense detection with Reasoned Alert triage and Calibrated local Engines"*.

- **What**: A fully local two-tier PDM (parallel decision model) pipeline for SOC alert triage and response recommendation. No data egress, no cloud APIs.
- **Status**: Code and data artifacts released with the preprint.

## Repository layout

- `oracle-pipeline/` — reference implementation of the full inference pipeline: state construction (Drain3 templating, key-line extraction), Tier-0 rules, light/heavy PDM tiers, per-question confidence gating, append-only audit log, and the Tier-3 browser console (bilingual). Live-range evidence for the paper's deployment section: the append-only audit log `oracle-pipeline/logs/audit.jsonl` (2026-09-28 to 2026-11-18), `oracle-pipeline/online.log`, and the operator decision snapshots `oracle-pipeline/ui/decisions/live-target-*.json`; the live window register is `evaluation/table-3-end-to-end-sec7/live_windows.json`. This directory is the `oracle-pipeline-v0.1` of the paper (git tag `oracle-pipeline-v0.1`).
- `suites/` — frozen oracle suite manifest (SHA-256 pinned partitions and provenance).
- `evaluation/` — evaluation and calibration harness: the unified baseline runner, the four-task evaluator, suite packing (typed-question conversion), and the fitted-temperature (Method A) calibration script. The harness is laid out one directory per paper table/figure, and `evaluation/INDEX.md` lists every first-hand artifact with its role: the appendix tables A–F (calibration arms, certified bound, laya gate replay, cam-lds per-class recall, gain curve, end-to-end and live-range configuration, configuration sensitivity, adversarial probe and option order), the §6.2 ModernBERT control, the Verdict-151M rows, the gate scripts (`evaluation/gate/`), and the training recipes. Paths inside files are sanitized.
- **License**: Apache-2.0 (code); suite labels CC BY-SA 4.0. See [LICENSE](LICENSE).

## Post-trained checkpoints (ModelScope)

| Model | Test tactic / exact | Link |
|---|---|---|
| ORACLE kev-4B (pointer CE) | 0.850 / 0.629 | [Reilover/oracle-kev4b](https://www.modelscope.cn/models/Reilover/oracle-kev4b) |
| ORACLE kev-0.8B (pointer CE) | 0.763 / 0.595 | [Reilover/oracle-kev08](https://www.modelscope.cn/models/Reilover/oracle-kev08) |
| ORACLE laya-421M (RLCD) | 0.724 / 0.522 (same-split) | [Reilover/oracle-laya-421m](https://www.modelscope.cn/models/Reilover/oracle-laya-421m) |
| ORACLE NanoJev-0.6B (SFT) | 0.670 / 0.567 | [Reilover/oracle-nanojev-0.6b](https://www.modelscope.cn/models/Reilover/oracle-nanojev-0.6b) |

Each checkpoint ships with a bilingual model card (base-model provenance with pinned revisions, training recipe, fitted-temperature usage, evaluation numbers with per-split provenance) and SHA256 manifests. Base weights are not redistributed; fetch them per the card.

## Supplementary evaluation: cloud Jev 1.13 (same-convention re-run)

`evaluation/cloud-jev-439/` — the commercial cloud PDM (Jev 1.13) evaluated on the frozen
oracle-v3 test split (439 windows / 1,756 questions) and development split (55 windows)
under the identical eleven-option convention: tactic 0.636 / exact 0.148 on test, with
per-window raw predictions (`predictions*.jsonl`), per-task analyses, and the runner.

## Source corpora

The four third-party training corpora are public datasets and are linked here rather than redistributed (the paper's §5.1 cites them):

| corpus (paper name) | source | reference |
|---|---|---|
| security-gym-v4 | Hugging Face `j-klawson/security-gym-v4`; full release on Zenodo | Lawson, K. (2026). Security-Gym Dataset v4.1. Zenodo. doi:10.5281/zenodo.21763493 |
| AIT-LDS | Zenodo, AIT Log Data Set V2.1 | Landauer, M., Skopik, F., Frank, M., Hotwagner, W., Wurzenberger, M., Rauber, A. (2026). doi:10.5281/zenodo.19483937; testbed paper: Landauer et al., IEEE Trans. Reliability 70(1):402–415, 2021, doi:10.1109/TR.2020.3031317 |
| linux-apt-2024 | Mendeley Data / Zenodo | Karim, S. S., Afzal, M., Iqbal, W., Abri, D. A. (2024). Data in Brief 54:110290, doi:10.1016/j.dib.2024.110290; data doi:10.5281/zenodo.10685642 |
| soc-alert-attack | Hugging Face `alirezaaminzadeh/soc-alert-attack-dataset` (Apache-2.0, no accompanying paper) | https://huggingface.co/datasets/alirezaaminzadeh/soc-alert-attack-dataset |

Per-corpus preparation (windowing, typed-question conversion, deduplication, SHA-256 manifests) is `evaluation/pack_suite.py`; the frozen manifests are under `suites/`.

## Citation

X. Xiong, J. Huang, Z. Wei, Y. Wang, and L. Niu, "ORACLE: Calibrated Parallel Decision Models for Local Alert Triage and Response Action Recommendation," 2026. Concept doi: 10.5281/zenodo.23092471.

Preprint record (v1): https://zenodo.org/record/23092472; the concept doi https://doi.org/10.5281/zenodo.23092471 always resolves to the latest version (CC BY-SA 4.0).

## Supplementary evaluation: baseline dev re-run (unified convention)

`evaluation/baseline-unify-dev/` — the eight baseline systems of the main
comparison re-evaluated on the 55-window development split under the same
11-option convention and runner as the test split (the paper's original dev
columns for these rows came from an earlier 4-option convention). Includes
per-model predictions, analyses,.

## Supplementary evaluation: GPU latency, CPU degradation, and cold start

`evaluation/gpu-latency/` — every local system re-measured on an idle GPU
(439-window test split, per-window medians): replaces the earlier CPU-based
latency column, verifies prediction consistency (HF-precision rows identical;
llama.cpp/vLLM rows differ only by sampling nondeterminism), and adds measured
CPU-degradation ratios and cold-start/first-window times.

## Paper-results bundle

`evaluation/paper-results/` — the per-experiment artifacts backing every number
in the paper's tables and figures: baseline test/dev re-runs
(BASELINE-UNIFY, V3-TEST-BASELINE), the four ORACLE training-line reports and
bench rows (T2/T3/T4), calibration and ModernBERT control (BERT-CALIB),
cross-domain transfer (CAM-LDS), the laya same-convention re-evaluation
(LAYA-FAMILY), the local-label gain curve (E3P-TEST-CONFIRM), end-to-end
cascade simulation (D1-E2E), the adversarial robustness probe
(ADVERSARIAL-PROBE), and the headline bootstrap intervals (CI-HEADLINE.json).


## evaluation/uniform-bf16 — Unified-convention re-evaluation (Table 2)
All Table 2 baseline rows re-run under one inference convention (same runner, 55/439 windows, bf16 local serving on idle GPU, deterministic decoding, cloud APIs at temperature 0) with accuracy, per-window latency, and ECE logged in the same run. Includes the E1/E2 reproduction gates (max |delta| <= 0.005) and a full old-vs-new cell-level diff.

## evaluation/config-sensitivity — Configuration-sensitivity audit (paper Appendix)
Factor-by-factor audit on the 439-window test split: reproducibility noise floor (local rows re-run 100% window-identical; cloud temperature-0 reruns agree on only 63-78% of windows), Q8-vs-bf16 quantization, fp32-vs-bf16, CPU-vs-GPU, co-tenancy, sampled-vs-greedy decoding, scoring protocol (5-sample counting vs prefill logprobs), and serving stack (llama.cpp vs vLLM). Backs the appendix table `tab:configsens`.

## evaluation/table-2-main-comparison-sec6/RESULTS-SUMMARY.md — One-page results ledger
The single entry point for every headline number in the paper, **computed directly from the experiment artifacts by `evaluation/generate_results_summary.py`** (never copied from the manuscript): per-row dev/test accuracy, ECE, and P50 for all 18 rows, reproduction gates, noise-floor and precision checks, the audit trail of corrected stale values, and the full latency ladder — each traceable to the directories below.

**Latest additions (2026-11-25):** MB temperature-stage bf16 re-test (`paper-results/BERT-CALIB/bert-bf16-test/`), vLLM cold-start precise measurement (`gpu-latency/coldstart/vllm-coldstart-precise.json`), and the kev-4B zero-shot 55-window dev re-evaluation (`paper-results/V3-TEST-BASELINE/`).
