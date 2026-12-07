#!/usr/bin/env python3
"""run_verdict_ft.py — WP-3：Verdict-151M 域内微调 checkpoint 的统一评测 runner。

与 EVAL/UNIFORM-BF16/run_uniform.py 的 run_verdict（L336–）逐字一致：
  - 四题构造（Choice/Score/Option/Level + question/description 文本）完全相同
    （直接 import pack_suite 的 TACTIC_CRITERIA/ACTION_CRITERIA，与 run_uniform 同源）；
  - state_text = str(rec['state'])；engine.evaluate 一次批 4 题；
  - 延迟 = engine.evaluate 前后 wall-clock（与零样本行同一测法）；
  - 行 schema 与 results_verdict_* 完全一致（emit 同款字段），主会话 T5/T6 脚本可直接算。
差异（均已在 REPORT 偏差清单登记）：
  - model_name_or_path 指向本地微调 checkpoint 目录（零样本为 HF 缓存 gliclass base）；
  - engine.calibrator 置 None：跑原始 logits（零样本行曾被仓库 calibrator.json 温度缩放——
    温度不改变 argmax，故 acc/exact/P50 不受影响，仅置信度不同；温度阶段由 WP-4 离线处理）；
  - 追加 probs_full（四题完整概率向量，含 insufficient evidence 位）供 ECE/NLL/method-B 使用；
  - 支持 calibration split（run_uniform argparse 只有 development|test）。
用法: run_verdict_ft.py --model <ckpt_dir> --split <development|test|calibration> --out <jsonl>
"""
import argparse, json, sys, time
from pathlib import Path

ORACLE = Path('<repo>')
SUITE = ORACLE / 'suites/oracle-v3'
sys.path.insert(0, str(ORACLE / 'code/suite'))

from pack_suite import TACTIC_CRITERIA, ACTION_CRITERIA  # noqa: E402

TACTICS = list(TACTIC_CRITERIA)
ACTIONS = list(ACTION_CRITERIA)
TASKS = ('tactic', 'urgent', 'severity', 'action')


def load_split(split):
    return [json.loads(l) for l in open(f'{SUITE}/{split}.jsonl')]


def resume(out):
    done = set()
    if Path(out).exists():
        for l in open(out):
            try:
                r = json.loads(l)
                if not r.get('error') and (r.get('pred') or {}).get('tactic') is not None:
                    done.add(r.get('id'))
            except Exception:
                pass
    return done


def emit(fh, rec, pred, probs=None, lat_ms=None, extra=None):
    labels = rec['_meta']['labels_full']
    row = {
        'id': rec['_meta']['id'], 'group': rec['_meta']['group_id'], 'source': rec['_meta']['source'],
        'label': {k: labels.get(k) for k in TASKS},
        'pred': pred, 'probs': probs,
        'latency_ms': round(lat_ms, 1) if lat_ms is not None else None,
    }
    if extra:
        row.update(extra)
    fh.write(json.dumps(row, ensure_ascii=False) + '\n')
    fh.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True, help='微调 checkpoint 目录')
    ap.add_argument('--split', required=True, choices=['development', 'test', 'calibration'])
    ap.add_argument('--out', required=True, help='输出 jsonl')
    ap.add_argument('--limit', type=int, default=None, help='只跑前 N 窗（冒烟）')
    a = ap.parse_args()

    from rlcd import DecisionEngine, Choice, Option, Score, Level

    recs = load_split(a.split)
    if a.limit:
        recs = recs[:a.limit]
    SEV_LV = [("low", "benign or informational, no response needed", 0.0),
              ("medium", "suspicious, needs investigation soon", 1.0),
              ("high", "likely incident, respond promptly", 2.0),
              ("critical", "active breach, immediate response", 3.0)]
    SEV_KEYS = [s[0] for s in SEV_LV]

    engine = DecisionEngine(model_name_or_path=a.model, device='cpu')
    engine.calibrator = None  # 原始 logits；理由见模块 docstring
    import torch as _t
    import os as _os
    print(f'engine loaded from {a.model}; calibrator forced None; '
          f'ort_session={bool(engine.ort_session)}; max_length={engine.max_length}', flush=True)
    print(f'ENV device=cpu dtype=fp32(PyTorch) torch={_t.__version__} '
          f'threads={_t.get_num_threads()} ncpu={_os.cpu_count()} '
          f'affinity={len(_os.sched_getaffinity(0))} log_device={a.model}', flush=True)

    done = resume(a.out)
    n = err = 0
    with open(a.out, 'a') as fh:
        for rec in recs:
            rid = rec['_meta']['id']
            if rid in done:
                continue
            st = rec['state']
            state_text = "\n".join(st["raw_log_lines"]) if isinstance(st, dict) else str(st)
            ch_t = Choice(id="tactic", question="Which MITRE ATT&CK tactic best matches this security alert?",
                          options=[Option(id=t, description=(t.replace("_", " ") + " attack activity") if t != "benign" else "normal business or administrative behavior") for t in TACTICS])
            ch_u = Choice(id="urgent", question="Does this alert require immediate human intervention?",
                          options=[Option(id="true", description="yes, urgent intervention needed"),
                                   Option(id="false", description="no, not urgent")])
            sc_s = Score(id="severity", question="Rate the severity of this security alert",
                         levels=[Level(id=sid, description=d, value=v) for sid, d, v in SEV_LV])
            ch_a = Choice(id="action", question="What is the best immediate response action?",
                          options=[Option(id=act, description=act.replace("_", " ")) for act in ACTIONS])
            t0 = time.time()
            try:
                res = engine.evaluate(context=state_text, queries=[ch_t, ch_u, sc_s, ch_a])
                got = {rr.id: rr for rr in res.results}
                sv = getattr(got["severity"], "selected_value", None)
                pred = {
                    'tactic': got["tactic"].selected_id,
                    'urgent': got["urgent"].selected_id == "true",
                    'severity': SEV_KEYS[min(int(round(sv)), 3)] if sv is not None else 'low',
                    'action': got["action"].selected_id,
                }
                conf = {k: getattr(got[k], "selected_probability", None) for k in got}
                probs_full = {k: dict(got[k].probabilities) for k in got}
                emit(fh, rec, pred, conf, (time.time() - t0) * 1000,
                     {'probs_full': probs_full, 'ckpt': a.model})
                n += 1
            except Exception as e:
                emit(fh, rec, None, None, (time.time() - t0) * 1000,
                     {'error': f'{type(e).__name__}: {str(e)[:120]}'})
                err += 1
            if (n + err) % 20 == 0:
                print(f'verdict-ft/{a.split}: {n + err}', flush=True)
    print(f'verdict-ft/{a.split}: +{n} ok, {err} err -> {a.out}', flush=True)


if __name__ == '__main__':
    main()
