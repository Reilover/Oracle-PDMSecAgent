"""验证 §3.3 命题 1（gating risk identity and bound）。
B 部分：离散总体上的精确有理数检验（恒等式 (i)、slack 公式、鲁棒界 (ii)，含对抗性 g 与边界 τ）。
C 部分：真实数据检验——Kev-4B 测试集 439 窗×4 题，方法 A 校准后的概率，逐 τ 计算
        实现 mishandling、E[1-conf|≥τ]、ECE_{≥τ}，核对 |err − E[1−conf|·]| ≤ ECE 与 err ≤ 1−τ+ECE。
"""
import json, os
from fractions import Fraction as F

# ---------- B：精确有理数检验 ----------
def exact_check():
    import itertools, random
    random.seed(7)
    # 离散总体：conf 取格点 p_k，权重 w_k，条件错误 g_k（任意，不必 1-p）
    grid = [F(i, 20) for i in range(1, 20)]          # 0.05..0.95
    taus = [F(i, 10) for i in range(1, 10)] + [F(1, 20), F(19, 20)]
    worst_i = worst_slack = worst_ii = F(0); tested = 0; tight_ii = 0
    for trial in range(300):
        w = [F(random.randint(1, 50)) for _ in grid]
        mode = trial % 3
        g = []
        for p in grid:
            if mode == 0:   g.append(1 - p)                                  # 校准
            elif mode == 1: g.append(min(F(1), (1 - p) * 2))                 # 过度自信
            else:           g.append(F(random.randint(0, 100), 100))         # 任意
        W = sum(w)
        for tau in taus:
            acc = [(wk, gk, pk) for pk, wk, gk in zip(grid, w, g) if pk >= tau]
            Wa = sum(a[0] for a in acc)
            if Wa == 0: continue
            err = sum(wk * gk for wk, gk, _ in acc) / Wa                       # err(τ)
            Eg = sum(wk * gk for wk, gk, _ in acc) / Wa                        # E[g(conf)|≥τ]（精确总体，无分箱）
            E1mc = sum(wk * (1 - pk) for wk, _, pk in acc) / Wa                # E[1-conf|≥τ]
            ece = sum(wk * abs(gk - (1 - pk)) for wk, gk, pk in acc) / Wa      # ECE_{≥τ}
            tested += 1
            worst_i = max(worst_i, abs(err - Eg))                              # (i) 恒等式
            worst_ii = max(worst_ii, max(F(0), abs(err - E1mc) - ece))         # (ii) 违背量
            if abs(err - E1mc) == ece: tight_ii += 1
            if mode == 0:  # 校准：slack 公式与 err ≤ 1−τ
                slack = (1 - tau) - err
                Es = sum(wk * (pk - tau) for wk, _, pk in acc) / Wa
                worst_slack = max(worst_slack, abs(slack - Es), max(F(0), err - (1 - tau)))
    print(f'[B] 精确检验 {tested} 个 (总体,τ) 组合：恒等式(i) 最大偏差 {worst_i}；slack/校准界最大违背 {worst_slack}；鲁棒界(ii) 最大违背 {worst_ii}；(ii) 取等的组合 {tight_ii}')
    assert worst_i == 0 and worst_slack == 0 and worst_ii == 0

# ---------- C：真实数据检验 ----------
def empirical_check():
    cand = ['<repo>/lab/experiments/oracle/T1-KEV4B/round3-v3/bench-test/rows-TmethodA.json']
    src = next((c for c in cand if os.path.exists(c)), None)
    if src:
        rows = json.load(open(src)); tag = os.path.basename(src)
    else:
        rows = json.load(open('<repo>/lab/experiments/oracle/EVAL/E3P-TEST-CONFIRM/bench-test-n200/rows.json')); tag = 'E3P rows (T=1 raw)'
    recs = []
    for r in rows:
        if r.get('variant', 'clean') != 'clean': continue
        p = r['p']; lab = r['label']
        if lab is None or lab >= len(p): continue
        conf = max(p); pred = p.index(conf)
        recs.append((r['question'], conf, int(pred != lab)))
    print(f'[C] 数据源 {tag}：{len(recs)} 题（{len(set(r[0] for r in recs))} 类问题）')
    def binned_ece(items, nb=15):
        if len(items) < nb * 2: nb = max(1, len(items) // 10)
        items = sorted(items); n = len(items); out = 0.0
        for b in range(nb):
            seg = items[b * n // nb:(b + 1) * n // nb]
            if not seg: continue
            c = sum(s[0] for s in seg) / len(seg); e = sum(s[1] for s in seg) / len(seg)
            out += len(seg) / n * abs(e - (1 - c))
        return out
    print(f'{"τ":>5} {"n_acc":>6} {"cov":>6} {"err(τ)":>7} {"E[1-conf]":>10} {"1-τ":>6} {"ECE≥τ":>7} {"|err-E|":>8} {"ii成立":>6} {"err≤1-τ+ECE":>12}')
    viol_ii = viol_bound = 0; out = []
    for tau in [0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95]:
        acc = [(c, e) for _, c, e in recs if c >= tau]
        if not acc: continue
        err = sum(e for _, e in acc) / len(acc); E1 = sum(1 - c for c, _ in acc) / len(acc)
        ece = binned_ece(acc); ok2 = abs(err - E1) <= ece + 1e-12; okb = err <= (1 - tau) + ece + 1e-12
        viol_ii += (not ok2); viol_bound += (not okb)
        print(f'{tau:5.2f} {len(acc):6d} {len(acc)/len(recs):6.3f} {err:7.3f} {E1:10.3f} {1-tau:6.3f} {ece:7.3f} {abs(err-E1):8.3f} {str(ok2):>6} {str(okb):>12}')
        out.append(dict(tau=tau, n_acc=len(acc), coverage=len(acc) / len(recs), err=err, E_1_minus_conf=E1, bound_naive=1 - tau, ece_acc=ece))
    print(f'[C] (ii) 违背 {viol_ii} 个 τ；推论 err ≤ 1−τ+ECE 违背 {viol_bound} 个 τ')
    json.dump(dict(source=tag, n=len(recs), rows=out), open('<home>/.hermes/cache/scratch/prop1_empirical.json', 'w'), indent=1)
    # 按问题类型的 τ=0.9 细看
    for q in ['tactic', 'urgent', 'severity', 'action']:
        acc = [(c, e) for qq, c, e in recs if qq == q and c >= 0.9]
        if acc: print(f'    {q:9s} τ=0.9: n={len(acc):4d} err={sum(e for _, e in acc)/len(acc):.3f} 1-τ=0.100 ECE≥τ={binned_ece(acc):.3f}')

exact_check(); empirical_check()
