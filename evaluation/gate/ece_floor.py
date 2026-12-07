"""交付线 test 拆分、部署温度、四题合并（micro）的 ECE，统一估计量（15 等频箱），用于 §5.5 的"ECE 下限"。"""
import json, math
B = '<repo>'
QS = ('tactic', 'urgent', 'severity', 'action')
def ece_eq(pairs, bins=15):
    pairs = sorted(pairs); n = len(pairs); e = 0.0
    for b in range(bins):
        seg = pairs[b * n // bins:(b + 1) * n // bins]
        if seg:
            c = sum(x[0] for x in seg) / len(seg); a = sum(1 - x[1] for x in seg) / len(seg); e += len(seg) / n * abs(a - c)
    return e
def ece_eq_exact(pairs, bins=15):
    """与 generate_results_summary.ece_equifreq 一致的切法（按 n//bins 分块）。"""
    pts = sorted(pairs); n = len(pts); k = max(1, n // bins); e = 0.0
    for i in range(0, n, k):
        chunk = pts[i:i + k]
        if not chunk: continue
        conf = sum(c for c, _ in chunk) / len(chunk); acc = sum(1 - w for _, w in chunk) / len(chunk)
        e += len(chunk) / n * abs(conf - acc)
    return e
def kev(path, T):
    out = []
    for r in json.load(open(path)):
        if r.get('variant', 'clean') != 'clean' or r.get('label') is None: continue
        lg = r['logits']; m = max(lg); ex = [math.exp((x - m) / T) for x in lg]; s = sum(ex); p = [e / s for e in ex]
        out.append((max(p), int(p.index(max(p)) != r['label'])))
    return out
laya = []
for l in open(f'{B}/EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl'):
    r = json.loads(l)
    for q in QS:
        pred, lab = r['pred'][q], r['label'][q]
        if isinstance(lab, bool) and isinstance(pred, str): pred = pred.lower() == 'true'
        laya.append((float(r['conf'][q]), int(pred != lab)))
rows = {'Kev-4B (T=2.047)': kev(f'{B}/T1-KEV4B/round3-v3/bench-test/rows.json', 2.04674778399355),
        'Kev-0.8B (T=1.910)': kev(f'{B}/T2-KEV08/v3-bench-test/rows.json', 1.909683207820833),
        'laya (RLCD native)': laya}
print(f'{"line":22s} {"n":>5} {"ECE(eqfreq n//15)":>18s} {"ECE(equal-freq 15)":>20s} {"per-type (eqfreq)":}')
for k, v in rows.items():
    per = {q: round(ece_eq([(c, w) for (c, w), qq in zip(v, [q for q in QS for _ in range(len(v) // 4)])] if False else []), 3) for q in QS}
    print(f'{k:22s} {len(v):5d} {ece_eq_exact(v):18.3f} {ece_eq(v):20.3f}')
# 分题型（需要题型信息，重算带标签）
def kev_typed(path, T):
    out = {}
    for r in json.load(open(path)):
        if r.get('variant', 'clean') != 'clean' or r.get('label') is None: continue
        lg = r['logits']; m = max(lg); ex = [math.exp((x - m) / T) for x in lg]; s = sum(ex); p = [e / s for e in ex]
        out.setdefault(r['question'], []).append((max(p), int(p.index(max(p)) != r['label'])))
    return out
laya_t = {}
for l in open(f'{B}/EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl'):
    r = json.loads(l)
    for q in QS:
        pred, lab = r['pred'][q], r['label'][q]
        if isinstance(lab, bool) and isinstance(pred, str): pred = pred.lower() == 'true'
        laya_t.setdefault(q, []).append((float(r['conf'][q]), int(pred != lab)))
for name, d in (('Kev-4B', kev_typed(f'{B}/T1-KEV4B/round3-v3/bench-test/rows.json', 2.04674778399355)), ('Kev-0.8B', kev_typed(f'{B}/T2-KEV08/v3-bench-test/rows.json', 1.909683207820833)), ('laya', laya_t)):
    print(name, 'per-type ECE:', {q: round(ece_eq_exact(d[q]), 3) for q in QS})
