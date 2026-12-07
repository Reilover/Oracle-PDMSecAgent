#!/usr/bin/env python3
"""命题认证表（表 C.4）数据：部署级联 laya-421M(light) → Kev-0.8B | Kev-4B(heavy) 的窗口级重放。
级联语义（oracle-pipeline/online.py gating.needs_tier2 + 逐题终局替换；D1-E2E REPORT 门控口径）：
  窗内任一题 light conf < τ_h → 整窗升级，heavy 重审四题并替换全部终局答案，再用同一门控（conf ≥ τ → auto）。
规则层（Tier 0）为确定性决策，不重放：全部 439 窗进入两级模型级联（保守口径）。
一手产物：light = EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl（部署评估口径逐窗 conf/pred；表 2 laya 行同源）
          heavy = T2-KEV08/v3-bench-test/rows-TmethodA.json（T=1.9097）| T1-KEV4B/round3-v3/bench-test/rows-TmethodA.json（T=2.0467）
认证量：实现 mishandling err(τ)、mean conf、ECE_{≥τ}（15 等频箱 micro）、认证上界 1-τ+ECE_{≥τ}、朴素 1-τ。
输出：EVAL/PROP1-CERT/oracle_cert.json（variants 按 heavy 分组；disp 为 3 位显示串，直接从原始值格式化）
"""
import json, os
BASE = '<repo>'
LIGHT = f'{BASE}/EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl'
HEAVY = {'kev08': f'{BASE}/T2-KEV08/v3-bench-test/rows-TmethodA.json',
         'kev4b': f'{BASE}/T1-KEV4B/round3-v3/bench-test/rows-TmethodA.json'}
OUT = f'{BASE}/EVAL/PROP1-CERT/oracle_cert.json'
TAUS = [0.75, 0.80, 0.85, 0.90, 0.95]; TAU_H = 0.70; SHIPPED_TAU = 0.90
QS = ('tactic', 'urgent', 'severity', 'action')

def load_light():
    out = {}
    for l in open(LIGHT):
        r = json.loads(l)
        for q in QS:
            pred, lab = r['pred'][q], r['label'][q]
            if isinstance(lab, bool) and isinstance(pred, str): pred = pred.lower() == 'true'
            out[(r['id'], q)] = (float(r['conf'][q]), int(pred != lab))
    return out

def load_heavy(path):
    out = {}
    for r in json.load(open(path)):
        if r.get('variant', 'clean') != 'clean' or r.get('label') is None: continue
        p = r['p']; c = max(p); out[(r['id'], r['question'])] = (c, int(p.index(c) != r['label']))
    return out

def ece_equifreq(pairs, bins=15):
    pairs = sorted(pairs); n = len(pairs)
    if n < bins * 2: bins = max(1, n // 10)
    e = 0.0
    for b in range(bins):
        seg = pairs[b * n // bins:(b + 1) * n // bins]
        if not seg: continue
        c = sum(x[0] for x in seg) / len(seg); a = sum(1 - x[1] for x in seg) / len(seg); e += len(seg) / n * abs(a - c)
    return e

light = load_light()
wins = {}
for (wid, q) in light: wins.setdefault(wid, []).append(q)
variants = {}
for tag, path in HEAVY.items():
    heavy = load_heavy(path); assert heavy.keys() == light.keys(), f'{tag}: 两线逐题 id 不一致'
    rows = []
    for tau in TAUS:
        acc = []; esc_w = 0
        for wid, qs in wins.items():
            lg = {q: light[(wid, q)] for q in qs}
            if any(c < TAU_H for c, _ in lg.values()):
                esc_w += 1; final = {q: heavy[(wid, q)] for q in qs}
            else:
                final = lg
            acc += [(c, e, q) for q, (c, e) in final.items() if c >= tau]
        acc = sorted(acc, key=lambda x: (x[0], x[1]))
        n = len(acc); err = sum(x[1] for x in acc) / n; mc = sum(x[0] for x in acc) / n
        ece = ece_equifreq([(x[0], x[1]) for x in acc])
        row = dict(tau=tau, tau_h=TAU_H, n_acc=n, n_total=len(light), auto_share=round(n / len(light), 4),
                   disp=dict(auto=f'{n / len(light):.3f}', err=f'{err:.3f}', conf=f'{mc:.3f}', ece=f'{ece:.3f}',
                             cert=f'{(1 - tau) + ece:.3f}', naive=f'{1 - tau:.3f}'),
                   err=round(err, 4), mean_conf=round(mc, 4), e_1_minus_conf=round(1 - mc, 4),
                   ece_acc=round(ece, 4), certified=round((1 - tau) + ece, 4), naive=round(1 - tau, 4),
                   escalated_window_share=round(esc_w / len(wins), 4),
                   prop_ii_holds=abs(err - (1 - mc)) <= ece + 1e-9, corollary_holds=err <= (1 - tau) + ece + 1e-9,
                   shipped=(tau == SHIPPED_TAU))
        if tau == SHIPPED_TAU:
            row['by_type'] = {q: dict(n=sum(1 for x in acc if x[2] == q),
                                      err=round(sum(x[1] for x in acc if x[2] == q) / max(1, sum(1 for x in acc if x[2] == q)), 4))
                              for q in QS}
        rows.append(row)
    variants[tag] = dict(heavy=path, escalated_window_share=round(esc_w / len(wins), 4), rows=rows)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(dict(source=dict(light=LIGHT, heavy=HEAVY), tau_h=TAU_H, shipped_tau=SHIPPED_TAU,
               semantics='window-level escalation (online.py needs_tier2; heavy replaces all four answers); rules not replayed',
               estimator='15 equal-frequency bins, micro, on accepted questions', variants=variants),
          open(OUT, 'w'), indent=1, ensure_ascii=False)
print(f'light=laya  windows={len(wins)}')
for tag, v in variants.items():
    print(f'--- heavy={tag}  升级窗份额 {v["escalated_window_share"]:.3f}')
    print(f'{"τ":>5} {"auto":>6} {"n":>5} {"err":>6} {"conf":>6} {"ECE≥τ":>7} {"cert":>6} {"1-τ":>5} {"ii":>5} {"cor":>4}')
    for r in v['rows']:
        print(f'{r["tau"]:5.2f} {r["auto_share"]:6.3f} {r["n_acc"]:5d} {r["err"]:6.3f} {r["mean_conf"]:6.3f} {r["ece_acc"]:7.3f} {r["certified"]:6.3f} {r["naive"]:5.3f} {str(r["prop_ii_holds"]):>5} {str(r["corollary_holds"]):>4}')
    print('   shipped by type:', {k: (x['n'], x['err']) for k, x in [x for x in v['rows'] if x['shipped']][0]['by_type'].items()})
