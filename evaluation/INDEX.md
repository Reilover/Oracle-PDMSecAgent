# Evaluation data index

Layout: one directory per paper table/figure or measurement; every file is a first-hand artifact behind a paper number. `gate/` holds the artifact-recompute scripts; the manuscript-reading consistency checkers are internal tooling and are not published. Paths inside files are sanitized (`<repo>`, `<home>`, `<disk>`, `<pipeline>`).

## ablation/

Ablations: laya gate share and the two-layer switch (a2b-v3).

| file | role |
|---|---|
| `a2/recompute.py` | script |
| `a2/result.json` | analysis / metrics |
| `a2/result_metrics.json` | analysis / metrics |
| `a2b-v3/gate_check.json` | analysis / metrics |
| `a2b-v3/gating_share.json` | analysis / metrics |
| `a2b-v3/infer_probs.py` | script |
| `a2b-v3/recompute.py` | script |
| `a2b-v3/recompute_gating.py` | script |
| `a2b-v3/result.json` | analysis / metrics |
| `a2b-v3/results_439.jsonl` | per-window records |

## baseline-unify-dev/

Baseline dev rows re-run under the unified convention (55 windows).

| file | role |
|---|---|
| `analysis_dsk_development.json` | analysis / metrics |
| `analysis_dsk_development.md` | analysis / metrics |
| `analysis_g2v6-qwen_development.json` | analysis / metrics |
| `analysis_g2v6-qwen_development.md` | analysis / metrics |
| `analysis_glm_development.json` | analysis / metrics |
| `analysis_glm_development.md` | analysis / metrics |
| `analysis_laya-zs_development.json` | analysis / metrics |
| `analysis_laya-zs_development.md` | analysis / metrics |
| `analysis_minicpm-gen_development.json` | analysis / metrics |
| `analysis_minicpm-gen_development.md` | analysis / metrics |
| `analysis_minicpm-opt_development.json` | analysis / metrics |
| `analysis_minicpm-opt_development.md` | analysis / metrics |
| `analysis_rule_development.json` | analysis / metrics |
| `analysis_rule_development.md` | analysis / metrics |
| `analysis_spark-gen_development.json` | analysis / metrics |
| `analysis_spark-gen_development.md` | analysis / metrics |
| `results_dsk_development.jsonl` | per-window records |
| `results_g2v6-qwen_development.jsonl` | per-window records |
| `results_glm_development.jsonl` | per-window records |
| `results_laya-zs_development.jsonl` | per-window records |
| `results_minicpm-gen_development.jsonl` | per-window records |
| `results_minicpm-opt_development.jsonl` | per-window records |
| `results_rule_development.jsonl` | per-window records |
| `results_spark-gen_development.jsonl` | per-window records |

## cloud-jev-439/

Commercial cloud PDM (Jev 1.13) evaluated on the frozen test (439) and development (55) splits under the identical convention.

| file | role |
|---|---|
| `analysis_cloud-jev_dev.json` | analysis / metrics |
| `analysis_cloud-jev_dev.md` | analysis / metrics |
| `analysis_cloud-jev_test.json` | analysis / metrics |
| `analysis_cloud-jev_test.md` | analysis / metrics |
| `predictions.jsonl` | per-window predictions |
| `predictions_dev.jsonl` | per-window records |
| `run_cloud_jev.py` | script |

## config-sensitivity/

Appendix F: configuration-sensitivity audit (noise floor, quantization, precision, CPU/GPU, co-tenancy, decoding, scoring protocol, serving stack).

| file | role |
|---|---|
| `aggregate_b.json` | analysis / metrics |
| `aggregate_b.py` | script |
| `analysis_b-gen_test.json` | analysis / metrics |
| `analysis_b-q8-greedy_test.json` | analysis / metrics |
| `analysis_c-logprobs_test.json` | analysis / metrics |
| `analysis_c-q8-5sam_test.json` | analysis / metrics |
| `analysis_c-q8-greedy_test.json` | analysis / metrics |
| `analysis_e1-nanojev-fp32_test.json` | analysis / metrics |
| `analysis_e1-nanojev_test.json` | analysis / metrics |
| `analysis_h-bf16gguf-greedy_test.json` | analysis / metrics |
| `analysis_h-gen_test.json` | analysis / metrics |
| `analysis_h-q8-greedy_test.json` | analysis / metrics |
| `analysis_kev08-zs_test.json` | analysis / metrics |
| `analysis_kev08_fp32_test.json` | analysis / metrics |
| `analysis_mb-bf16_development.json` | analysis / metrics |
| `analysis_nanojev-zs_test.json` | analysis / metrics |
| `results_b-q8-greedy_r1_test.jsonl` | per-window records |
| `results_b-q8-greedy_r2_test.jsonl` | per-window records |
| `results_b-q8-greedy_test.jsonl` | per-window records |
| `results_c-q8-5sam_test.jsonl` | per-window records |
| `results_c-q8-greedy_test.jsonl` | per-window records |
| `results_e1-nanojev-fp32_test.jsonl` | per-window records |
| `results_f1-glm_r2_test.jsonl` | per-window records |
| `results_f2-dsk_r2_test.jsonl` | per-window records |
| `results_h-bf16gguf-greedy_test.jsonl` | per-window records |
| `results_h-q8-greedy_r1_test.jsonl` | per-window records |
| `results_h-q8-greedy_r2_test.jsonl` | per-window records |
| `results_h-q8-greedy_test.jsonl` | per-window records |
| `results_kev08_fp32_test.jsonl` | per-window records |
| `results_kev08_r1_test.jsonl` | per-window records |
| `results_kev08_r2_test.jsonl` | per-window records |
| `results_mb-cpu_development.jsonl` | per-window records |

## fig-4-accuracy-latency/

Figure 4: accuracy–latency plane of all eighteen systems.

| file | role |
|---|---|
| `gpu-latency-summary.json` | analysis / metrics |
| `kev4b-zeroshot-test-analysis.json` | analysis / metrics |

## fig-e3p-gain-curve-sec6-5/

Figure (§6.5): local-label gain curve; per-tier test confirmation analyses.

| file | role |
|---|---|
| `test_n050_analysis.json` | analysis / metrics |
| `test_n050_analysis.md` | analysis / metrics |
| `test_n200_analysis.json` | analysis / metrics |
| `test_n200_analysis.md` | analysis / metrics |

## fig-reliability-sec6-3/

Figure (§6.3): reliability diagrams.

| file | role |
|---|---|
| `reliability-diagrams.json` | analysis / metrics |

## fig-risk-coverage-sec6-3/

Figure (§6.3): risk–coverage curves.

| file | role |
|---|---|
| `batch0-results.json` | analysis / metrics |
| `risk-coverage-curves.json` | analysis / metrics |

## fig-training-loss-sec5/

Figure (§5): training-loss curves.

| file | role |
|---|---|
| `laya-loss.jsonl` | per-window records |
| `nanokev-loss.jsonl` | per-window records |

## figures/

Figure-generation scripts (vector PDF output).

| file | role |
|---|---|
| `plot_accuracy_latency_v3.py` | script |
| `plot_e3p_gain_curve.py` | script |
| `plot_reliability.py` | script |
| `plot_risk_coverage.py` | script |
| `plot_system_comparison.py` | script |
| `plot_train_loss.py` | script |

## gate/

Artifact-recompute scripts: certified bound, acceptance floor, Proposition 1 check, Table 2 one-page summary. Manuscript-reading consistency checkers are internal tooling and are not published.

| file | role |
|---|---|
| `compute_cert.py` | certified bound over the τ sweep (Table C.2) |
| `ece_floor.py` | acceptance-line ECE floor |
| `generate_results_summary.py` | recomputes every headline number from artifacts |
| `verify_prop1.py` | Proposition 1 numerical check |

## gpu-latency/

Per-system P50 latency on an idle GPU, CPU degradation, cold-start measurements.

| file | role |
|---|---|
| `aggregate.py` | script |
| `coldstart/cpuctl-minicpm.json` | analysis / metrics |
| `coldstart/cpuctl-spark.json` | analysis / metrics |
| `coldstart/g2v6-qwen_firstwindow.json` | analysis / metrics |
| `coldstart/g2v6-qwen_inprocess.json` | analysis / metrics |
| `coldstart/kev08-zs.json` | analysis / metrics |
| `coldstart/kev08-zs_firstwindow.json` | analysis / metrics |
| `coldstart/kev08-zs_inprocess.json` | analysis / metrics |
| `coldstart/kev4b-zs.json` | analysis / metrics |
| `coldstart/kev4b-zs_firstwindow.json` | analysis / metrics |
| `coldstart/kev4b-zs_inprocess.json` | analysis / metrics |
| `coldstart/laya-zs_inprocess.json` | analysis / metrics |
| `coldstart/llamacpp-minicpm-cpu.json` | analysis / metrics |
| `coldstart/llamacpp-minicpm-gpu.json` | analysis / metrics |
| `coldstart/llamacpp-spark-cpu.json` | analysis / metrics |
| `coldstart/llamacpp-spark-gpu.json` | analysis / metrics |
| `coldstart/minicpm-gen_firstwindow.json` | analysis / metrics |
| `coldstart/minicpm-gen_inprocess.json` | analysis / metrics |
| `coldstart/minicpm-opt_firstwindow.json` | analysis / metrics |
| `coldstart/minicpm-opt_inprocess.json` | analysis / metrics |
| `coldstart/modernbert_inprocess.json` | analysis / metrics |
| `coldstart/nanojev-zs_inprocess.json` | analysis / metrics |
| `coldstart/oracle_p50.json` | analysis / metrics |
| `coldstart/oracle_p50_partial.json` | analysis / metrics |
| `coldstart/spark-gen_firstwindow.json` | analysis / metrics |
| `coldstart/spark-gen_inprocess.json` | analysis / metrics |
| `coldstart/vllm-coldstart-precise.json` | analysis / metrics |
| `coldstart/vllm-qwen-gpu.json` | analysis / metrics |
| `coldstart_http.py` | script |
| `gpu_latency_runner.py` | script |
| `launch_llamacpp.sh` | artifact |
| `laya_bf16.py` | script |
| `oracle_p50.py` | script |
| `report_gen.py` | script |
| `results/results_g2v6-qwen_test_gpu.jsonl` | per-window records |
| `results/results_kev08-zs_test_gpu.jsonl` | per-window records |
| `results/results_laya-zs_test_gpu.jsonl` | per-window records |
| `results/results_minicpm-gen_test_gpu.jsonl` | per-window records |
| `results/results_minicpm-opt_test_gpu.jsonl` | per-window records |
| `results/results_modernbert_development_gpu.jsonl` | per-window records |
| `results/results_nanojev-zs_test_gpu.jsonl` | per-window records |
| `results/results_spark-gen_test_gpu.jsonl` | per-window records |
| `summary.json` | analysis / metrics |

## sec-6-1-retraining-stability/

§6.2 retraining-stability check (seed re-runs).

| file | role |
|---|---|
| `seed1-test-analysis.json` | analysis / metrics |
| `seed2-test-analysis.json` | analysis / metrics |

## sec-6-2-modernbert-control/

§6.2 control paragraph: ModernBERT same-corpus non-PDM baseline, its majority-class collapse, and the class-weighted retrain (negative result).

| file | role |
|---|---|
| `bert_calib_eval_bal.py` | script |
| `majority_collapse.json` | analysis / metrics |
| `majority_collapse.py` | majority-class collapse analysis |
| `mb_balanced_eval.py` | weighted-retrain evaluation |
| `metrics.json` | analysis / metrics |
| `results_mb-bal3_development.jsonl` | per-window records |
| `results_mb-bal3_test.jsonl` | per-window records |
| `results_mb-bal_development.jsonl` | per-window records |
| `results_mb-bal_test.jsonl` | per-window records |

## sec-6-2-two-layer-complementarity/

§6.2 two-layer complementarity (φ correlation, dev choice ECE).

| file | role |
|---|---|
| `complementarity.json` | analysis / metrics |
| `complementarity.py` | script |

## sec-6-3-calibration-gating/

§6.3 and appendix C: temperature-scaling arms (calibration split, five-fold OOF, bootstrap), certified mishandling bound over the τ sweep, laya gate replay.

| file | role |
|---|---|
| `acceptance_metrics.json` | analysis / metrics |
| `calib-methodB-kev08-v3.json` | analysis / metrics |
| `calib-methodB-kev4b-v3.json` | analysis / metrics |
| `compute_cert.py` | certified bound over the τ sweep (Table C.2) |
| `ece_floor.json` | analysis / metrics |
| `gating_share.json` | analysis / metrics |
| `kev08-test-methodA-formal.json` | analysis / metrics |
| `kev08-test-rows-TmethodA.json` | analysis / metrics |
| `kev4b-calib-rows.json` | analysis / metrics |
| `kev4b-test-methodA-formal.json` | analysis / metrics |
| `kev4b-test-rows-TmethodA.json` | analysis / metrics |
| `layagate-a2b-v3-gating_share.json` | analysis / metrics |
| `layagate-a2b-v3-result.json` | analysis / metrics |
| `layagate-a2b-v3-results_439.jsonl` | per-window records |
| `option-order-summary.json` | analysis / metrics |
| `oracle_cert.json` | analysis / metrics |
| `result.json` | analysis / metrics |
| `zeroshot_ours_v3.jsonl` | per-window records |

## sec-6-3-cross-domain-camlds/

§6.4 and appendix B: cam-lds per-line per-class recall, counterfactual coverage bound.

| file | role |
|---|---|
| `camlds-counterfactual.json` | analysis / metrics |
| `camlds-results-kev08.jsonl` | per-window records |
| `camlds-results-kev4b.jsonl` | per-window records |
| `camlds-results-laya.jsonl` | per-window records |
| `camlds-results-nanojev.jsonl` | per-window records |
| `counterfactual.json` | analysis / metrics |
| `results_kev08-v3.jsonl` | per-window records |
| `results_kev4b-v3.jsonl` | per-window records |
| `results_laya-v3.jsonl` | per-window records |
| `results_nanojev-v3.jsonl` | per-window records |

## sec-6-4-adversarial-probe/

§8 and appendix F: in-log adversarial windows (stealth / overt) and option-order flips per architecture.

| file | role |
|---|---|
| `PROBE-MANIFEST.json` | analysis / metrics |
| `eval_nonstealth_driver.py` | script |
| `eval_option_order_laya.py` | script |
| `eval_option_order_nanojev.py` | script |
| `gen_adversarial_probe.py` | script |
| `gen_adversarial_probe_nonstealth.py` | script |
| `order_summary.json` | analysis / metrics |
| `results_kev4b.jsonl` | per-window records |
| `results_kev4b_dual.jsonl` | per-window records |
| `results_kev4b_nonstealth.jsonl` | per-window records |

## table-1-horse-race-sec5/

Table 1 (§5): four-way horse race on the 55-window development suite.

| file | role |
|---|---|
| `kev4b-dev-analysis.json` | analysis / metrics |
| `laya-dev-results.jsonl` | per-window records |
| `nanojev-dev-initial.json` | analysis / metrics |

## table-2-main-comparison-sec6/

Table 2 (§6.2): the eighteen-system main comparison; per-row predictions/analyses and the one-page summary generated from artifacts.

| file | role |
|---|---|
| `RESULTS-SUMMARY.md` | summary |
| `analyze_ft.py` | script |
| `analyze_zsv2.py` | script |
| `generate_results_summary.py` | recomputes every headline number from artifacts |
| `kev08-oracle-dev-predictions.jsonl` | per-window records |
| `kev08-oracle-test-predictions.jsonl` | per-window records |
| `kev08-zeroshot-dev-analysis.json` | analysis / metrics |
| `kev4b-oracle-dev-predictions.jsonl` | per-window records |
| `kev4b-oracle-test-predictions.jsonl` | per-window records |
| `laya-test-results.jsonl` | per-window records |
| `qwen-dev-analysis.json` | analysis / metrics |
| `qwen-test-analysis.json` | analysis / metrics |
| `report.json` | analysis / metrics |
| `results_verdict-ft-ep1_development.jsonl` | per-window records |
| `results_verdict-ft-ep2_development.jsonl` | per-window records |
| `results_verdict-ft-ep3_development.jsonl` | per-window records |
| `results_verdict-ft_calibration.jsonl` | per-window records |
| `results_verdict-ft_development.jsonl` | per-window records |
| `results_verdict-ft_test.jsonl` | per-window records |
| `results_verdict-zsv2_calibration.jsonl` | per-window records |
| `results_verdict-zsv2_development.jsonl` | per-window records |
| `results_verdict-zsv2_test.jsonl` | per-window records |
| `rows.jsonl` | per-window records |
| `rules-dev-analysis.json` | analysis / metrics |
| `rules-test-analysis.json` | analysis / metrics |
| `verdict-151m-ece.json` | analysis / metrics |

## table-2-verdict-ft-epochs/

Table 2 Verdict row: per-epoch validation metrics of the in-domain fine-tune (control, not a fifth line).

| file | role |
|---|---|
| `verdict-ft-epoch_1-val_metrics.json` | analysis / metrics |
| `verdict-ft-epoch_2-val_metrics.json` | analysis / metrics |
| `verdict-ft-epoch_3-val_metrics.json` | analysis / metrics |

## table-3-end-to-end-sec7/

§7 and appendix E: end-to-end system runs (light→heavy cascade, heavy-tier comparison, per-layer escalation attribution) and the live-range configuration (live window register).

| file | role |
|---|---|
| `d1-4b-tier2-kev4b-439.jsonl` | per-window records |
| `d1-4b-tier2-kev4b_439.jsonl` | per-window records |
| `d1-4b-tier2-latency.json` | analysis / metrics |
| `d1-4b-tier2-matrix.json` | analysis / metrics |
| `d1-4b-tier2-routing_share.json` | analysis / metrics |
| `d1-4b-tier2-sys_accuracy.json` | analysis / metrics |
| `d1-4b-tier2-tau_scan.json` | analysis / metrics |
| `d1-e2e-REPORT.md` | summary |
| `d1-e2e-gpu_latency.json` | analysis / metrics |
| `d1-e2e-latency.json` | analysis / metrics |
| `d1-e2e-records.jsonl` | per-window records |
| `d1-e2e-routing_share.json` | analysis / metrics |
| `d1-e2e-sys_accuracy.json` | analysis / metrics |
| `d1-e2e-tau_scan.json` | analysis / metrics |
| `d1_records.jsonl` | per-window records |
| `d2-escalation-matrix.json` | analysis / metrics |
| `kev4b_439.jsonl` | per-window records |
| `live_windows.json` | live-range window register (Table E.2 recomputed from this file) |

## training-recipes/

Training and evaluation recipes: ModernBERT baseline, Verdict-151M (zero-shot published weights and in-domain fine-tune), laya RLCD, suite converter.

| file | role |
|---|---|
| `run_verdict_ft.py` | script |
| `train_bert_baseline.py` | script |
| `train_laya_rlcd.py` | script |
| `train_verdict_rlcd.py` | script |
| `verdict_converter.py` | script |

## uniform-bf16/

Unified-convention re-evaluation of all Table 2 rows (runner and per-row predictions).

| file | role |
|---|---|
| `aggregate_a.json` | analysis / metrics |
| `aggregate_a.py` | script |
| `analysis_b-gen_development.json` | analysis / metrics |
| `analysis_b-gen_development.md` | analysis / metrics |
| `analysis_b-gen_test.json` | analysis / metrics |
| `analysis_b-gen_test.md` | analysis / metrics |
| `analysis_c-logprobs_development.json` | analysis / metrics |
| `analysis_c-logprobs_development.md` | analysis / metrics |
| `analysis_c-logprobs_test.json` | analysis / metrics |
| `analysis_c-logprobs_test.md` | analysis / metrics |
| `analysis_e1-nanojev_development.json` | analysis / metrics |
| `analysis_e1-nanojev_development.md` | analysis / metrics |
| `analysis_e1-nanojev_test.json` | analysis / metrics |
| `analysis_e1-nanojev_test.md` | analysis / metrics |
| `analysis_e2-laya_development.json` | analysis / metrics |
| `analysis_e2-laya_development.md` | analysis / metrics |
| `analysis_e2-laya_test.json` | analysis / metrics |
| `analysis_e2-laya_test.md` | analysis / metrics |
| `analysis_f1-glm_development.json` | analysis / metrics |
| `analysis_f1-glm_development.md` | analysis / metrics |
| `analysis_f1-glm_test.json` | analysis / metrics |
| `analysis_f1-glm_test.md` | analysis / metrics |
| `analysis_f2-dsk_development.json` | analysis / metrics |
| `analysis_f2-dsk_development.md` | analysis / metrics |
| `analysis_f2-dsk_test.json` | analysis / metrics |
| `analysis_f2-dsk_test.md` | analysis / metrics |
| `analysis_h-gen_development.json` | analysis / metrics |
| `analysis_h-gen_development.md` | analysis / metrics |
| `analysis_h-gen_test.json` | analysis / metrics |
| `analysis_h-gen_test.md` | analysis / metrics |
| `analysis_mb-bf16_development.json` | analysis / metrics |
| `analysis_mb-bf16_development.md` | analysis / metrics |
| `analysis_verdict_test.json` | analysis / metrics |
| `analysis_verdict_test.md` | analysis / metrics |
| `coldstart.json` | analysis / metrics |
| `logs/pilot_h_result.txt` | artifact |
| `results_b-gen_development.jsonl` | per-window records |
| `results_b-gen_test.jsonl` | per-window records |
| `results_c-logprobs_development.jsonl` | per-window records |
| `results_c-logprobs_test.jsonl` | per-window records |
| `results_e1-nanojev_development.jsonl` | per-window records |
| `results_e1-nanojev_test.jsonl` | per-window records |
| `results_e2-laya_development.jsonl` | per-window records |
| `results_e2-laya_test.jsonl` | per-window records |
| `results_f1-glm_development.jsonl` | per-window records |
| `results_f1-glm_test.jsonl` | per-window records |
| `results_f2-dsk_development.jsonl` | per-window records |
| `results_f2-dsk_test.jsonl` | per-window records |
| `results_h-gen_development.jsonl` | per-window records |
| `results_h-gen_test.jsonl` | per-window records |
| `results_mb-bf16_development.jsonl` | per-window records |
| `results_mb-bf16_test.jsonl` | per-window records |
| `results_verdict_test.jsonl` | per-window records |
| `results_verdict_v-dev_development.jsonl` | per-window records |
| `run_uniform.py` | script |

## Top-level harness files

| file | role |
|---|---|
| `INDEX.md` | summary |
| `evaluate.py` | script |
| `pack_suite.py` | script |
| `seed_methodA.py` | script |
| `v3_baseline_runner.py` | script |
