#!/usr/bin/env python3
"""T6-MAJORITY-COLLAPSE：非 PDM 对照（ModernBERT 四头 CE 分类器）是否塌缩到多数类。
从一手产物现算（只读）：
  - 各系统在 test 439 窗上：tactic 预测为 benign 的份额；
  - exact match（四题全对）分 benign 窗 / 攻击窗；攻击窗 tactic 准确率；
  - 平凡基线（恒 benign / urgent=False / severity=low / action=no_action）的 exact。
输出 majority_collapse.json；供 §6.3 与 fig3(system-comparison) 引用，并登记入总闸绊线。
数据源：
  MB-CE      EVAL/UNIFORM-BF16/results_mb-bf16_test.jsonl（pred 四题）
  MB-CE dev  EVAL/UNIFORM-BF16/results_mb-bf16_development.jsonl
  MB-weighted(1ep/3ep) EVAL/UNIFORM-BF16-BALANCED{,-EP3}/results_mb-bal{,3}_{test,development}.jsonl（B 步逆频率加权 CE 重训，负结果）
  Kev-4B/0.8B T1/T2 rows-TmethodA.json（部署温度 p），benign 判定取 suites/oracle-v3/test.jsonl
  laya       EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl
"""
import json, collections, os
B = '<repo>'
QS = ('tactic', 'urgent', 'severity', 'action')
MAJ = {'tactic': 'benign', 'urgent': False, 'severity': 'low', 'action': 'no_action'}

def correct_q(pred, lab):
    if isinstance(lab, bool):
        p = (pred.lower() == 'true') if isinstance(pred, str) else bool(pred); return p == lab
    if isinstance(lab, int) and isinstance(pred, str) and pred.isdigit(): return int(pred) == lab
    return pred == lab
def is_maj(lab):
    return all(correct_q_pred_ok(lab[q], MAJ[q]) for q in QS)
def correct_q_pred_ok(a, b):
    if isinstance(b, bool): return (a.lower() == 'true') if isinstance(a, str) else bool(a) == b
    return a == b

def from_pred_jsonl(path):
    W, LAB = {}, {}
    for l in open(path):
        r = json.loads(l)
        if not r.get('pred') or not r.get('label'): continue
        W[r['id']] = {q: correct_q(r['pred'][q], r['label'][q]) for q in QS}
        LAB[r['id']] = r['label']
    return W, LAB
def kev_windows(path, suite_labels):
    W = collections.defaultdict(dict)
    for r in json.load(open(path)):
        if r.get('variant', 'clean') != 'clean' or r.get('label') is None: continue
        p = r['p']; W[r['id']][r['question']] = (p.index(max(p)) == r['label'])
    return dict(W), {w: suite_labels[w] for w in W}
def suite_labels(path):
    out = {}
    for l in open(path):
        r = json.loads(l); q = r['questions']
        out[r['_meta']['id']] = {k: q[k]['label'] for k in QS}
    return out

def stats(W, LAB, PRED=None):
    ben = [w for w in W if LAB[w]['tactic'] == 'benign']; atk = [w for w in W if LAB[w]['tactic'] != 'benign']
    ex = lambda ws: (sum(all(W[w][q] for q in QS) for w in ws) / len(ws)) if ws else None
    tac = lambda ws: (sum(W[w]['tactic'] for w in ws) / len(ws)) if ws else None
    out = dict(n=len(W), n_benign=len(ben), n_attack=len(atk),
               exact_all=round(ex(list(W)), 4), exact_benign=round(ex(ben), 4) if ex(ben) is not None else None,
               exact_attack=round(ex(atk), 4) if ex(atk) is not None else None,
               tactic_attack=round(tac(atk), 4) if tac(atk) is not None else None,
               benign_share=round(len(ben) / len(W), 4))
    if PRED is not None:
        bp = sum(1 for w in W if PRED[w]['tactic'] == 'benign')
        out['pred_benign_share'] = round(bp / len(W), 4); out['pred_benign_n'] = bp
    return out

res = {'_source': __doc__.strip().split('\n')[0], '_estimator': 'window-level exact over four questions; benign = tactic label benign; attack = tactic label != benign'}
test_lab = suite_labels(f'{B}/suites/oracle-v3/test.jsonl'); dev_lab = suite_labels(f'{B}/suites/oracle-v3/development.jsonl')
# 平凡基线
def majority_labels(LAB):
    return {q: collections.Counter(LAB[w][q] for w in LAB).most_common(1)[0][0] for q in QS}
def trivial_windows(LAB, maj):
    return {w: {q: (LAB[w][q] == maj[q]) for q in QS} for w in LAB}
mt = majority_labels(test_lab); triv = trivial_windows(test_lab, mt)
res['trivial_test'] = stats(triv, test_lab); res['trivial_test']['majority_labels'] = {q: str(v) for q, v in mt.items()}
md = majority_labels(dev_lab); triv_d = trivial_windows(dev_lab, md)
res['trivial_development'] = stats(triv_d, dev_lab); res['trivial_development']['majority_labels'] = {q: str(v) for q, v in md.items()}
# MB-CE
for split, f in (('test', 'results_mb-bf16_test.jsonl'), ('development', 'results_mb-bf16_development.jsonl')):
    W, LAB = from_pred_jsonl(f'{B}/EVAL/UNIFORM-BF16/{f}')
    P = {l_id: json.loads(l)['pred'] for l in open(f'{B}/EVAL/UNIFORM-BF16/{f}') for l_id in [json.loads(l)['id']]}
    res[f'modernbert_ce_{split}'] = stats(W, LAB, P)
# MB-balanced（B 步重训后存在才有）
for split in ('test', 'development'):
    f = f'{B}/EVAL/UNIFORM-BF16-BALANCED/results_mb-balanced_{split}.jsonl'
    if os.path.exists(f):
        W, LAB = from_pred_jsonl(f); P = {json.loads(l)['id']: json.loads(l)['pred'] for l in open(f)}
        res[f'modernbert_balanced_{split}'] = stats(W, LAB, P)
# B 步：逆频率加权 CE 重训（1 epoch 按 dev 选 / 3 epoch 全程），结果目录 UNIFORM-BF16-BALANCED{,-EP3}
for name, f in (('modernbert_weighted_1ep_test', f'{B}/EVAL/UNIFORM-BF16-BALANCED/results_mb-bal_test.jsonl'),
                ('modernbert_weighted_1ep_development', f'{B}/EVAL/UNIFORM-BF16-BALANCED/results_mb-bal_development.jsonl'),
                ('modernbert_weighted_3ep_test', f'{B}/EVAL/UNIFORM-BF16-BALANCED-EP3/results_mb-bal3_test.jsonl'),
                ('modernbert_weighted_3ep_development', f'{B}/EVAL/UNIFORM-BF16-BALANCED-EP3/results_mb-bal3_development.jsonl')):
    if os.path.exists(f):
        W, LAB = from_pred_jsonl(f); P = {json.loads(l)['id']: json.loads(l)['pred'] for l in open(f)}
        res[name] = stats(W, LAB, P)
# ORACLE Kev lines + laya
for name, p in (('oracle_kev4b_test', f'{B}/T1-KEV4B/round3-v3/bench-test/rows-TmethodA.json'), ('oracle_kev08_test', f'{B}/T2-KEV08/v3-bench-test/rows-TmethodA.json')):
    W, LAB = kev_windows(p, test_lab); res[name] = stats(W, LAB)
W, LAB = from_pred_jsonl(f'{B}/EVAL/LAYA-FAMILY/zeroshot_ours_v3.jsonl'); res['oracle_laya_test'] = stats(W, LAB)
os.makedirs(f'{B}/EVAL/T6-MAJORITY-COLLAPSE', exist_ok=True)
json.dump(res, open(f'{B}/EVAL/T6-MAJORITY-COLLAPSE/majority_collapse.json', 'w'), indent=1, ensure_ascii=False)
for k, v in res.items():
    if k.startswith('_'): continue
    print(f"{k:28s} n={v['n']:4d} ben={v['n_benign']:3d} exact all/ben/atk = {v['exact_all']:.3f}/{str(v['exact_benign']):>6}/{str(v['exact_attack']):>6}  tactic_atk={str(v['tactic_attack']):>6}  pred_benign={v.get('pred_benign_share','-')} ({v.get('pred_benign_n','-')})")
