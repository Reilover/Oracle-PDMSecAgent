#!/usr/bin/env python3
"""verdict_converter.py — WP-1：oracle-v3 suite → Verdict train.py JSONL（GLiClass NLI 风格）。

契约（与 EVAL/UNIFORM-BF16/run_uniform.py 的 run_verdict 完全一致，逐字节）：
  - 四题 question 文本 = run_verdict 的 Choice/Score question；
  - 候选 label 文本 = rlcd core.formatting.format_query() 对同一 query 生成的 labels
    （choice: "It is {desc}"...；score: "{desc} (Value: v)"...；末位自动附 "insufficient evidence"）；
  - state 文本 = str(rec['state'])（run_verdict 对字符串 state 的处理）；
  - target_id = suite 标签（urgent bool→"true"/"false"；severity int 0-3→low/medium/high/critical）。
训练 prompt = build_model_input(question, text, labels) == engine.evaluate 的 choice/score prompt，
故训练/推理模板零错位。

自检：题数 15,041×4=60,164；各题标签分布与 suite 一致；训练集无 range-windows 来源；
每个 target_id ∈ 候选 id；候选集合全记录一致且 == format_query 输出。

用法: verdict_converter.py <suite_split.jsonl> <out.jsonl> [--expect-windows N]
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path

ORACLE = Path('<repo>')
VERDICT = Path('<home>/Mylocllm/Verdict-open-jev')

sys.path.insert(0, str(ORACLE / 'code/suite'))          # pack_suite
sys.path.insert(0, str(VERDICT))                        # rlcd / core

from pack_suite import TACTIC_CRITERIA, ACTION_CRITERIA   # noqa: E402
from rlcd import Choice, Option, Score, Level              # noqa: E402
from core.formatting import format_query                   # noqa: E402

TACTICS = list(TACTIC_CRITERIA)
ACTIONS = list(ACTION_CRITERIA)
SEV_LV = [("low", "benign or informational, no response needed", 0.0),
          ("medium", "suspicious, needs investigation soon", 1.0),
          ("high", "likely incident, respond promptly", 2.0),
          ("critical", "active breach, immediate response", 3.0)]
SEV_KEYS = [s[0] for s in SEV_LV]
INSUFFICIENT_ID = "__insufficient_evidence__"

RANGE_SOURCES = ("range-windows", "range-windows-ssh")


def build_queries():
    """与 run_uniform.run_verdict 逐字相同的四题构造。"""
    ch_t = Choice(id="tactic", question="Which MITRE ATT&CK tactic best matches this security alert?",
                  options=[Option(id=t, description=(t.replace("_", " ") + " attack activity") if t != "benign" else "normal business or administrative behavior") for t in TACTICS])
    ch_u = Choice(id="urgent", question="Does this alert require immediate human intervention?",
                  options=[Option(id="true", description="yes, urgent intervention needed"),
                           Option(id="false", description="no, not urgent")])
    sc_s = Score(id="severity", question="Rate the severity of this security alert",
                 levels=[Level(id=sid, description=d, value=v) for sid, d, v in SEV_LV])
    ch_a = Choice(id="action", question="What is the best immediate response action?",
                  options=[Option(id=a, description=a.replace("_", " ")) for a in ACTIONS])
    return [ch_t, ch_u, sc_s, ch_a]


def candidate_schema(query):
    """用 rlcd 自己的 format_query 生成候选 (id, description) —— 与推理逐字节一致。"""
    _text, labels, ids = format_query("__CONTEXT__", query)
    assert labels[-1] == "insufficient evidence" and ids[-1] == INSUFFICIENT_ID
    return list(zip(ids, labels)), query.question


def target_id(qid, label):
    if qid == "urgent":
        return "true" if bool(label) else "false"
    if qid == "severity":
        assert isinstance(label, int) and 0 <= label <= 3, f"severity label 非法: {label!r}"
        return SEV_KEYS[label]
    return str(label)


def convert(suite_path, out_path, check_range=True):
    queries = build_queries()
    schemas = {q.id: candidate_schema(q) for q in queries}
    for qid, (cands, _q) in schemas.items():
        print(f"  {qid}: {len(cands)} candidates, e.g. {cands[0][1]!r} / 末位 {cands[-1][1]!r}")

    suite_label_dist = {q: Counter() for q in schemas}
    out_dist = {q: Counter() for q in schemas}
    sources, cand_sets = Counter(), {q: set(map(repr, schemas[q][0])) for q in schemas}
    n_windows = n_q = 0
    bad_range, bad_target, schema_mismatch = [], [], []

    with open(out_path, 'w', encoding='utf-8') as out:
        for line in open(suite_path, encoding='utf-8'):
            rec = json.loads(line)
            meta = rec['_meta']
            wid = meta['id']
            sources[meta['source']] += 1
            if meta['source'] in RANGE_SOURCES:
                bad_range.append(wid)
            st = rec['state']
            assert isinstance(st, str), f"{wid}: state 非字符串 ({type(st)})"
            state_text = str(st)
            n_windows += 1
            for q in queries:
                qid = q.id
                cands, question = schemas[qid]
                lab = rec['questions'][qid]['label']
                suite_label_dist[qid][str(lab)] += 1
                tid = target_id(qid, lab)
                cand_ids = [c[0] for c in cands]
                if tid not in cand_ids:
                    bad_target.append((wid, qid, tid))
                if set(map(repr, cands)) != cand_sets[qid]:
                    schema_mismatch.append((wid, qid))
                row = {
                    "id": f"{wid}:{qid}",
                    "question": question,
                    "text": state_text,
                    "candidates": [{"id": i, "description": d} for i, d in cands],
                    "target_id": tid,
                    "is_abstention": False,
                    "abstention_subtype": "in_scope",
                }
                out.write(json.dumps(row, ensure_ascii=False) + '\n')
                out_dist[qid][tid] += 1
                n_q += 1

    print(f"\n  windows={n_windows} questions={n_q} sources={dict(sources)}")
    def norm_key(qid, k):
        if qid == 'urgent':
            return 'true' if str(k) in ('True', 'true') else 'false'
        if qid == 'severity':
            return SEV_KEYS[int(k)]
        return str(k)
    for qid in schemas:
        s = {norm_key(qid, k): v for k, v in suite_label_dist[qid].items()}
        o = dict(out_dist[qid])
        print(f"  {qid}: suite_dist(normalized)={dict(s)}")
        print(f"  {qid}: out_dist           ={o}  match={s == o}")
        if s != o:
            bad_target.append((qid, 'DIST', ''))
    checks = {
        'no_range_windows_in_train': (not bad_range) if check_range else True,
        'all_targets_valid': not bad_target,
        'candidate_schema_stable': not schema_mismatch,
    }
    if bad_range:
        print(f"  !! range-windows 来源 {len(bad_range)}: {bad_range[:5]}")
    if bad_target:
        print(f"  !! 非法 target/分布不一致 {len(bad_target)}: {bad_target[:5]}")
    if schema_mismatch:
        print(f"  !! 候选 schema 漂移 {len(schema_mismatch)}: {schema_mismatch[:5]}")
    return n_windows, n_q, checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('suite', help='suites/oracle-v3/<split>.jsonl')
    ap.add_argument('out', help='输出 train.py 格式 JSONL')
    ap.add_argument('--expect-windows', type=int, default=None)
    ap.add_argument('--no-range-check', action='store_true',
                    help='dev/test/calib 本就是 range-windows 域时关闭该检查')
    a = ap.parse_args()
    print(f"verdict_converter: {a.suite} -> {a.out}")
    n_w, n_q, checks = convert(a.suite, a.out, check_range=not a.no_range_check)
    if a.expect_windows is not None and n_w != a.expect_windows:
        print(f"  !! 窗数 {n_w} != 期望 {a.expect_windows}")
        checks['window_count'] = False
    ok = all(checks.values())
    print(f"SELF-CHECK {'PASS' if ok else 'FAIL'}: {checks}")
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
