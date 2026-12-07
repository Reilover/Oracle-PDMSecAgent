#!/usr/bin/env python3
"""analyze_ft.py — WP-4/WP-5：T7-VERDICT-FT 产物分析与报告数据。

输入（全部一手产物，只读）：
  EVAL/T7-VERDICT-FT/UNIFORM/results_verdict-ft-ep{1,2,3}_development.jsonl  逐 epoch dev（选 epoch）
  EVAL/T7-VERDICT-FT/UNIFORM/results_verdict-ft_{split}.jsonl                 选定 epoch 的 dev/test/calib
  EVAL/UNIFORM-BF16/results_verdict_test.jsonl + results_verdict_v-dev_development.jsonl  零样本对照
输出：
  EVAL/T7-VERDICT-FT/report.json   全部数字
  EVAL/T7-VERDICT-FT/rows.jsonl    kev 格式行（calib/dev/test，供 method-B 复算）
口径：
  - exact = 四题全对（窗级）；攻击窗/benign 窗拆分定义同 T6-MAJORITY-COLLAPSE（tactic label 是否 benign）；
  - tactic ECE = 15 等频分箱（按置信度排序等量切分）|acc−conf| 加权；
  - method B 温度 = kev.metrics.fit_temperature(rows, **TEMPERATURE_FIT)（micro-NLL，121 点对数网格 0.25..4），
    在 calibration 分区（55 窗 × 4 题 = 220 行）拟合；
  - native calibrator arm = artifacts/v2/calibrator.json 的 per_k/global 温度按各题候选数 k 施加
    （k: tactic=12→global 2.8039 / urgent=3→5.0069 / severity=5→3.0560 / action=9→1.6668）；
  - exact bootstrap CI：窗级重采样 1000 次，seed 0，百分位 2.5/97.5。
"""
import json, math, sys
from collections import Counter
from pathlib import Path

import numpy as np

B = Path('<repo>')
T7 = B / 'EVAL/T7-VERDICT-FT'
UNI = B / 'EVAL/UNIFORM-BF16'
sys.path.insert(0, str(B / 'code/suite'))
from pack_suite import TACTIC_CRITERIA, ACTION_CRITERIA  # noqa: E402

TACTICS = list(TACTIC_CRITERIA)
ACTIONS = list(ACTION_CRITERIA)
SEV_KEYS = ['low', 'medium', 'high', 'critical']
INSUF = '__insufficient_evidence__'
ORDERS = {
    'tactic': TACTICS + [INSUF],
    'urgent': ['true', 'false', INSUF],
    'severity': SEV_KEYS + [INSUF],
    'action': ACTIONS + [INSUF],
}
QTYPES = {'tactic': 'choice', 'urgent': 'choice', 'severity': 'score', 'action': 'choice'}
TASKS = ('tactic', 'urgent', 'severity', 'action')
NATIVE_T = {'tactic': 2.8039, 'urgent': 5.0069, 'severity': 3.0560, 'action': 1.6668}
EPS = 1e-9

# ---- kev.metrics 直接按文件加载（不连带 kev 包其他依赖） ----
import importlib.util
spec = importlib.util.spec_from_file_location('kev_metrics', '<home>/Mylocllm/kev/kev-repo/kev/metrics.py')
kevm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kevm)


def load_rows(path):
    rows = []
    for l in open(path):
        r = json.loads(l)
        if r.get('error') or not r.get('pred') or (r.get('pred') or {}).get('tactic') is None:
            continue
        rows.append(r)
    return rows


def label_idx(task, lab):
    if task == 'urgent':
        return 1 if lab is False or str(lab).lower() == 'false' else 0  # 'true'=0, 'false'=1
    if task == 'severity':
        if isinstance(lab, str):
            return SEV_KEYS.index(lab)
        return int(lab)
    return ORDERS[task].index(lab)


def kev_rows(res_rows, split):
    """results 行 → kev 格式行（含 logits=log p，温度数学与真 logits 等价）。"""
    out = []
    for r in res_rows:
        for task in TASKS:
            pf = r['probs_full'][task]
            p = [max(float(pf.get(i, 0.0)), EPS) for i in ORDERS[task]]
            p = [x / sum(p) for x in p]
            out.append({
                'id': f"{r['id']}:{task}", 'split': split, 'task': task, 'type': QTYPES[task],
                'variant': 'clean', 'source': r['source'],
                'label': label_idx(task, r['label'][task]),
                'p': p, 'logits': [math.log(x) for x in p], 'inference_temperature': 1.0,
            })
    return out


def q_correct(task, pred, lab):
    if task == 'urgent':
        return bool(pred) == bool(lab)
    return pred == lab


def tempered_p(p, T):
    z = np.asarray([math.log(max(x, EPS)) for x in p]) / T
    e = np.exp(z - z.max())
    return (e / e.sum()).tolist()


def ece_eqfreq(conf, correct, bins=15):
    """15 等频分箱 ECE。"""
    conf = np.asarray(conf, dtype=float)
    correct = np.asarray(correct, dtype=float)
    order = np.argsort(conf)
    n = len(conf)
    e = 0.0
    edges = [int(round(i * n / bins)) for i in range(bins + 1)]
    for a, b in zip(edges[:-1], edges[1:]):
        if b > a:
            idx = order[a:b]
            e += (b - a) / n * abs(correct[idx].mean() - conf[idx].mean())
    return float(e)


def nll_of(rows, T_by_task=None):
    vals = []
    for r in rows:
        T = 1.0 if T_by_task is None else T_by_task[r['task']]
        vals.append(kevm.nll_at_temperature(r, T))
    return float(np.mean(vals))


def split_stats(res_rows, name, T_meth=None):
    """一个 results 文件的全部窗级/题级指标。"""
    n = len(res_rows)
    per_q = {}
    for task in TASKS:
        ok = [q_correct(task, r['pred'][task], r['label'][task]) for r in res_rows]
        per_q[task] = round(float(np.mean(ok)), 4)
    exact_flags = [all(q_correct(t, r['pred'][t], r['label'][t]) for t in TASKS) for r in res_rows]
    exact = round(float(np.mean(exact_flags)), 4)
    # 拆分
    ben = [i for i, r in enumerate(res_rows) if r['label']['tactic'] == 'benign']
    atk = [i for i, r in enumerate(res_rows) if r['label']['tactic'] != 'benign']
    def ex(idx): return round(float(np.mean([exact_flags[i] for i in idx])), 4) if idx else None
    def tac(idx): return round(float(np.mean([q_correct('tactic', res_rows[i]['pred']['tactic'], res_rows[i]['label']['tactic']) for i in idx])), 4) if idx else None
    # tactic ECE（15 等频）：raw / methodB tempered / native tempered
    def tact_conf(r):
        if r.get('probs_full') and 'tactic' in r['probs_full']:
            return max(r['probs_full']['tactic'].values())
        return float(r['probs']['tactic'])  # 零样本行：selected_probability
    conf = [tact_conf(r) for r in res_rows]
    corr = [q_correct('tactic', r['pred']['tactic'], r['label']['tactic']) for r in res_rows]
    ece_raw = ece_eqfreq(conf, corr)
    ece_meth = ece_eqfreq(conf, corr) if T_meth is None else ece_eqfreq(
        [max(tempered_p([r['probs_full']['tactic'].get(i, 0.0) for i in ORDERS['tactic']], T_meth)) for r in res_rows], corr)
    # 预测分布
    pd = Counter(r['pred']['tactic'] for r in res_rows)
    lat = [r['latency_ms'] for r in res_rows if r.get('latency_ms') is not None]
    out = {
        'split': name, 'n_windows': n,
        'acc': per_q, 'exact': exact,
        'attack_benign': {
            'n_benign': len(ben), 'n_attack': len(atk),
            'benign_share': round(len(ben) / n, 4) if n else None,
            'exact_benign': ex(ben), 'exact_attack': ex(atk),
            'tactic_acc_benign': tac(ben), 'tactic_acc_attack': tac(atk),
        },
        'tactic_ece15_eqfreq': {'raw': round(ece_raw, 4), 'tempered_methodB': round(ece_meth, 4)},
        'pred_tactic_top': pd.most_common(3),
        'pred_tactic_benign_share': round(pd.get('benign', 0) / n, 4) if n else None,
    }
    if lat:
        out['p50_ms'] = round(float(np.median(lat)), 1)
        out['p90_ms'] = round(float(np.percentile(lat, 90)), 1)
        out['mean_ms'] = round(float(np.mean(lat)), 1)
    return out


def bootstrap_exact_ci(res_rows, samples=1000, seed=0):
    flags = np.asarray([all(q_correct(t, r['pred'][t], r['label'][t]) for t in TASKS) for r in res_rows], dtype=float)
    rng = np.random.default_rng(seed)
    n = len(flags)
    stats = np.empty(samples)
    for i in range(samples):
        idx = rng.integers(0, n, n)
        stats[i] = flags[idx].mean()
    return {'mean': round(float(flags.mean()), 4),
            'ci95': [round(float(np.percentile(stats, 2.5)), 4), round(float(np.percentile(stats, 97.5)), 4)],
            'samples': samples, 'seed': seed, 'unit': 'window'}


def main():
    report = {}

    # ---- 1. 逐 epoch dev（选 epoch） ----
    epochs = {}
    for k in (1, 2, 3):
        p = T7 / f'UNIFORM/results_verdict-ft-ep{k}_development.jsonl'
        rows = load_rows(p)
        st = split_stats(rows, f'dev-ep{k}')
        epochs[k] = st
        print(f"ep{k} dev: exact={st['exact']} tactic={st['acc']['tactic']} "
              f"urgent={st['acc']['urgent']} sev={st['acc']['severity']} action={st['acc']['action']}")
    best = sorted(epochs, key=lambda k: (epochs[k]['exact'], epochs[k]['acc']['tactic']), reverse=True)[0]
    print(f"SELECTED epoch {best} (dev exact, 平局看 tactic)")
    report['epoch_selection'] = {'per_epoch_dev': {str(k): epochs[k] for k in epochs}, 'selected_epoch': best,
                                 'criterion': 'development exact (tie -> tactic acc)'}

    # ---- 2. 最终三 split ----
    krows = {}
    final = {}
    for split in ('development', 'test', 'calibration'):
        p = T7 / f'UNIFORM/results_verdict-ft_{split}.jsonl'
        rows = load_rows(p)
        krows[split] = kev_rows(rows, split)
        final[split] = split_stats(rows, split)
        print(f"{split}: exact={final[split]['exact']} tactic={final[split]['acc']['tactic']} "
              f"p50={final[split].get('p50_ms')}")

    # ---- 3. method B 温度（calibration 220 行，micro 121 点） ----
    T_fit = kevm.fit_temperature(krows['calibration'], **kevm.TEMPERATURE_FIT)
    print(f"method B temperature = {T_fit} (fit={kevm.TEMPERATURE_FIT})")
    # 重算 tempered ECE/NLL
    for split in ('development', 'test'):
        rows = load_rows(T7 / f'UNIFORM/results_verdict-ft_{split}.jsonl')
        conf = [max(tempered_p([r['probs_full']['tactic'].get(i, 0.0) for i in ORDERS['tactic']], T_fit)) for r in rows]
        corr = [q_correct('tactic', r['pred']['tactic'], r['label']['tactic']) for r in rows]
        final[split]['tactic_ece15_eqfreq']['tempered_methodB'] = round(ece_eqfreq(conf, corr), 4)
        final[split]['nll'] = {
            'raw': round(nll_of(krows[split]), 4),
            'tempered_methodB': round(nll_of(krows[split], {t: T_fit for t in TASKS}), 4),
            'native_calibrator': round(nll_of(krows[split], NATIVE_T), 4),
        }
        final[split]['tactic_ece15_eqfreq']['native_calibrator'] = round(ece_eqfreq(
            [max(tempered_p([r['probs_full']['tactic'].get(i, 0.0) for i in ORDERS['tactic']], NATIVE_T['tactic'])) for r in rows],
            corr), 4)
    report['temperature'] = {
        'methodB': {'T': float(T_fit), 'fit': kevm.TEMPERATURE_FIT,
                    'fit_split': 'calibration (55 windows x 4 questions = 220 rows, micro-NLL)'},
        'native_calibrator_per_k': dict(NATIVE_T),
        'native_calibrator_source': 'artifacts/v2/calibrator.json (banking 校准, 全局 T=2.8039, per_k)',
    }
    report['final'] = final
    report['exact_bootstrap_test'] = bootstrap_exact_ci(load_rows(T7 / 'UNIFORM/results_verdict-ft_test.jsonl'))
    report['exact_bootstrap_dev'] = bootstrap_exact_ci(load_rows(T7 / 'UNIFORM/results_verdict-ft_development.jsonl'))

    # ---- 4. 零样本对照（同口径重算） ----
    zs = {}
    for split, f in (('test', 'results_verdict_test.jsonl'), ('development', 'results_verdict_v-dev_development.jsonl')):
        p = UNI / f
        if not p.exists():
            continue
        rows = load_rows(p)
        st = split_stats(rows, f'zeroshot-{split}')
        # 零样本行 probs 为 selected_probability（经原生 calibrator），tactic ECE 同法重算
        conf = [r['probs']['tactic'] for r in rows if r.get('probs') and r['probs'].get('tactic') is not None]
        corr = [q_correct('tactic', r['pred']['tactic'], r['label']['tactic']) for r in rows
                if r.get('probs') and r['probs'].get('tactic') is not None]
        st['tactic_ece15_eqfreq'] = {'raw_from_selected_prob_post_native_cal': round(ece_eqfreq(conf, corr), 4)}
        zs[split] = st
        print(f"zeroshot {split}: exact={st['exact']} tactic={st['acc']['tactic']} p50={st.get('p50_ms')}")
    report['zeroshot_reference'] = zs

    # ---- 5. rows.jsonl + report.json ----
    with open(T7 / 'rows.jsonl', 'w') as f:
        for split in ('calibration', 'development', 'test'):
            for r in krows[split]:
                f.write(json.dumps(r) + '\n')
    with open(T7 / 'report.json', 'w') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\nWROTE {T7/'report.json'} and {T7/'rows.jsonl'}")


if __name__ == '__main__':
    main()
