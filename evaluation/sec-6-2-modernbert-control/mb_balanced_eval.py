#!/usr/bin/env python3
"""MB 类平衡对照（B 步）指标汇总：从一手产物现算，输出 mb_balanced.json（表 2 替换行 + §6.3 句 + fig3/fig4 点的依据）。
输入：
  EVAL/UNIFORM-BF16-BALANCED/results_mb-bal_{development,test}.jsonl  —— 逐窗 pred/probs/latency_ms（GPU bf16）
  EVAL/BERT-CALIB-BALANCED/bert_calib_result.json                     —— 温度拟合后的 per-head acc/ECE15/NLL（calib 拟合、test/dev 出数）
约定：acc/exact 温度不变；ECE = tactic ECE 15 等频桶、部署温度后（表 2 ECE(tactic) 口径）；P50 = latency_ms 中位数。
"""
import json, statistics, collections, sys
B = '<repo>'
QS = ('tactic', 'urgent', 'severity', 'action')
def correct_q(pred, lab):
    if isinstance(lab, bool):
        p = (pred.lower() == 'true') if isinstance(pred, str) else bool(pred); return p == lab
    if isinstance(lab, int) and isinstance(pred, str) and pred.isdigit(): return int(pred) == lab
    return pred == lab
def accs(path):
    R = [json.loads(l) for l in open(path)]
    acc = {q: round(sum(correct_q(r['pred'][q], r['label'][q]) for r in R) / len(R), 3) for q in QS}
    exact = round(sum(all(correct_q(r['pred'][q], r['label'][q]) for q in QS) for r in R) / len(R), 3)
    lat = sorted(r['latency_ms'] for r in R); p50 = round(statistics.median(lat), 1)
    ben = [r for r in R if r['label']['tactic'] == 'benign']; atk = [r for r in R if r['label']['tactic'] != 'benign']
    pb = sum(1 for r in R if r['pred']['tactic'] == 'benign')
    return dict(n=len(R), acc=acc, exact=exact, p50_ms=p50,
                pred_benign=f'{pb}/{len(R)}', exact_attack=round(sum(all(correct_q(r['pred'][q], r['label'][q]) for q in QS) for r in atk) / len(atk), 3),
                tactic_attack=round(sum(correct_q(r['pred']['tactic'], r['label']['tactic']) for r in atk) / len(atk), 3),
                n_attack=len(atk))
res = {'_doc': __doc__.strip().split('\n')[0]}
for split in ('development', 'test'):
    res[split] = accs(f'{B}/EVAL/UNIFORM-BF16-BALANCED/results_mb-bal_{split}.jsonl')
calib = json.load(open(f'{B}/EVAL/BERT-CALIB-BALANCED/bert_calib_result.json'))
res['_bert_calib_keys'] = list(calib.keys())
# 尽量把温度与 ECE/NLL 带出来（字段名以 bert_calib_eval 实际输出为准）
for k in ('temperature', 'T', 'fitted_temperature'):
    if k in calib: res['temperature'] = calib[k]
for split in ('development', 'test'):
    for cand in (f'{split}', f'tempered_{split}', f'{split}_tempered'):
        if cand in calib and isinstance(calib[cand], dict) and 'tactic' in calib[cand]:
            res[f'{split}_tempered'] = {h: calib[cand][h] for h in calib[cand] if h in ('tactic', 'urgent', 'severity', 'action', 'micro', 'exact')}
json.dump(res, open(f'{B}/EVAL/T6-MAJORITY-COLLAPSE/mb_balanced.json', 'w'), indent=1, ensure_ascii=False)
for s in ('development', 'test'):
    print(s, res[s])
print('calib keys:', res['_bert_calib_keys']); print({k: res[k] for k in res if k.endswith('_tempered') or k == 'temperature'})
