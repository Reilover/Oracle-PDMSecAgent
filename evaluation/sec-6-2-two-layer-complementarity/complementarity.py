#!/usr/bin/env python3
"""两层选型证据（§5.4 "Why two layers"）：
1) 部署两线在 test 上的错误相关（φ）与"heavy 纠正 light 错误"的比例，对照同族两 Kev 线；
2) dev choice 任务（tactic+action）raw 温度下的 pooled ECE（15 等频箱），对照 laya RLCD 原生 0.123（T4-LAYA/REPORT-V3）。
一手产物：EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl；T1-KEV4B/round3-v3/bench{,-test}/rows.json|rows-TmethodA.json；T2-KEV08/v3-bench{,-test}/rows.json|rows-TmethodA.json
输出：EVAL/T5-COMPLEMENTARITY/complementarity.json
"""
import json, statistics, os
B = '<repo>'
QS = ('tactic', 'urgent', 'severity', 'action')
OUT = f'{B}/EVAL/T5-COMPLEMENTARITY/complementarity.json'

def load_laya():
    o = {}
    for l in open(f'{B}/EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl'):
        r = json.loads(l)
        for q in QS:
            pred, lab = r['pred'][q], r['label'][q]
            if isinstance(lab, bool) and isinstance(pred, str): pred = pred.lower() == 'true'
            o[(r['id'], q)] = int(pred != lab)
    return o

def load_kev(p):
    o = {}
    for r in json.load(open(p)):
        if r.get('variant', 'clean') != 'clean' or r.get('label') is None: continue
        pp = r['p']; o[(r['id'], r['question'])] = int(pp.index(max(pp)) != r['label'])
    return o

def phi(A, B):
    ks = [k for k in A if k in B]; ma = [A[k] for k in ks]; mb = [B[k] for k in ks]; n = len(ks)
    ea = sum(ma) / n; eb = sum(mb) / n
    cov = sum((a - ea) * (b - eb) for a, b in zip(ma, mb)) / n
    ph = cov / (statistics.pstdev(ma) * statistics.pstdev(mb))
    both = sum(a and b for a, b in zip(ma, mb))
    return dict(n=n, err_A=round(ea, 3), err_B=round(eb, 3), phi=round(ph, 3), both_wrong=round(both / n, 3),
                P_B_wrong_given_A_wrong=round(both / max(1, sum(ma)), 3), B_corrects_A_share=round(1 - both / max(1, sum(ma)), 3))

def ece(pairs, bins=15):
    pairs = sorted(pairs); n = len(pairs); e = 0.0
    for b in range(bins):
        seg = pairs[b * n // bins:(b + 1) * n // bins]
        if seg:
            c = sum(x[0] for x in seg) / len(seg); a = sum(1 - x[1] for x in seg) / len(seg); e += len(seg) / n * abs(a - c)
    return round(e, 3)

laya = load_laya(); k4 = load_kev(f'{B}/T1-KEV4B/round3-v3/bench-test/rows-TmethodA.json'); k8 = load_kev(f'{B}/T2-KEV08/v3-bench-test/rows-TmethodA.json')
dev_choice_ece = {}
for tag, p in (('Kev-4B', f'{B}/T1-KEV4B/round3-v3/bench/rows.json'), ('Kev-0.8B', f'{B}/T2-KEV08/v3-bench/rows.json')):
    R = json.load(open(p))
    dev_choice_ece[tag] = ece([(max(r['p']), int(r['p'].index(max(r['p'])) != r['label'])) for r in R
                               if r.get('variant', 'clean') == 'clean' and r['question'] in ('tactic', 'action') and r.get('label') is not None])
out = dict(source='test 439 窗×4 题；dev choice 任务 raw 温度', phi_laya_kev4b=phi(laya, k4), phi_laya_kev08=phi(laya, k8), phi_kev08_kev4b=phi(k8, k4),
           dev_choice_ece_raw=dev_choice_ece, laya_dev_choice_ece_rlcd_native=0.123, note='φ 为错误指示变量的皮尔逊相关（φ 系数）；B_corrects_A_share = 1 − P(both wrong | A wrong)')
os.makedirs(os.path.dirname(OUT), exist_ok=True); json.dump(out, open(OUT, 'w'), indent=1, ensure_ascii=False)
print(json.dumps(out, ensure_ascii=False, indent=1))
