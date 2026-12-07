#!/usr/bin/env python3
"""analyze_zsv2.py — 零样本行重跑（已发布权重 heman10x/rlcd-modernbert-151m）分析。

输入：EVAL/T7-VERDICT-FT/UNIFORM/results_verdict-zsv2_{development,test,calibration}.jsonl
（同 run_verdict_ft.py：engine.calibrator=None、raw probs、PyTorch fp32 CPU）
动作：与 FT 行同口径计算全部指标（method B 温度在 zsv2 calibration 220 行上拟合），
追加到 report.json 新键 zero_shot_published；rows 追加进 rows.jsonl（split=zsv2-*）。
"""
import json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from analyze_ft import (T7, TASKS, load_rows, kev_rows, split_stats, tempered_p,
                        nll_of, ece_eqfreq, q_correct, bootstrap_exact_ci, kevm,
                        ORDERS)


def zsv2_krows(res_rows, split):
    out = []
    for r in res_rows:
        for task in TASKS:
            pf = r['probs_full'][task]
            p = [max(float(pf.get(i, 0.0)), 1e-9) for i in ORDERS[task]]
            p = [x / sum(p) for x in p]
            out.append({
                'id': f"{r['id']}:{task}", 'split': f'zsv2-{split}', 'task': task,
                'type': {'tactic': 'choice', 'urgent': 'choice', 'severity': 'score', 'action': 'choice'}[task],
                'variant': 'clean', 'source': r['source'],
                'label': (1 if r['label'][task] is False or str(r['label'][task]).lower() == 'false' else 0) if task == 'urgent'
                         else (['low', 'medium', 'high', 'critical'].index(r['label'][task]) if isinstance(r['label'][task], str) else int(r['label'][task])) if task == 'severity'
                         else ORDERS[task].index(r['label'][task]),
                'p': p, 'logits': [float(np.log(x)) for x in p], 'inference_temperature': 1.0,
            })
    return out


def main():
    krows, final = {}, {}
    for split in ('development', 'test', 'calibration'):
        rows = load_rows(T7 / f'UNIFORM/results_verdict-zsv2_{split}.jsonl')
        assert len(rows) == (55 if split != 'test' else 439), f'{split}: {len(rows)}'
        krows[split] = zsv2_krows(rows, split)
        final[split] = split_stats(rows, f'zsv2-{split}')
        print(f"zsv2 {split}: exact={final[split]['exact']} tactic={final[split]['acc']['tactic']} "
              f"p50={final[split].get('p50_ms')} benign_pred={final[split]['pred_tactic_benign_share']}")

    T_fit = kevm.fit_temperature(krows['calibration'], **kevm.TEMPERATURE_FIT)
    print(f'zsv2 method B temperature = {T_fit}')
    for split in ('development', 'test'):
        rows = load_rows(T7 / f'UNIFORM/results_verdict-zsv2_{split}.jsonl')
        conf = [max(tempered_p([r['probs_full']['tactic'].get(i, 0.0) for i in ORDERS['tactic']], T_fit)) for r in rows]
        corr = [q_correct('tactic', r['pred']['tactic'], r['label']['tactic']) for r in rows]
        final[split]['tactic_ece15_eqfreq']['tempered_methodB'] = round(ece_eqfreq(conf, corr), 4)
        final[split]['nll'] = {
            'raw': round(nll_of(krows[split]), 4),
            'tempered_methodB': round(nll_of(krows[split], {t: T_fit for t in TASKS}), 4),
        }

    out = {
        'weights': 'heman10x/rlcd-modernbert-151m published v2 (sha256 verified)',
        'runner': 'code/eval/run_verdict_ft.py (calibrator=None, raw probs, PyTorch fp32 CPU 36 threads, nice -n 10)',
        'methodB': {'T': float(T_fit), 'fit': kevm.TEMPERATURE_FIT, 'fit_split': 'zsv2 calibration (220 rows, micro-NLL)'},
        'splits': final,
        'exact_bootstrap_test': bootstrap_exact_ci(load_rows(T7 / 'UNIFORM/results_verdict-zsv2_test.jsonl')),
        'exact_bootstrap_dev': bootstrap_exact_ci(load_rows(T7 / 'UNIFORM/results_verdict-zsv2_development.jsonl')),
    }

    # 追加进 report.json（新键，不动旧键）
    rep = json.load(open(T7 / 'report.json'))
    rep['zero_shot_published'] = out
    with open(T7 / 'report.json', 'w') as f:
        json.dump(rep, f, indent=2, ensure_ascii=False)
    # rows.jsonl 追加 zsv2 行
    with open(T7 / 'rows.jsonl', 'a') as f:
        for split in ('calibration', 'development', 'test'):
            for r in krows[split]:
                f.write(json.dumps(r) + '\n')
    print(f"WROTE report.json['zero_shot_published'] + appended zsv2 rows ({sum(len(v) for v in krows.values())})")


if __name__ == '__main__':
    main()
