#!/usr/bin/env python3
"""B1 非PDM基线: ModernBERT-base + 四任务多头分类器
同一 v3 语料(suites/oracle-v3 train/development), 与 ORACLE 同数据定位 substrate 必要性。
预期(计划书): tactic 0.72-0.78 / ECE>0.20 / 无 risk-coverage 能力——压力测试。
用法: python3 train_bert_baseline.py --train ... --dev ... --out ...
"""
import argparse, json, os, sys, time
import numpy as np

import torch
from torch import nn
from torch.utils.data import Dataset, DataLoader
from transformers import AutoTokenizer, AutoModel

TACTICS = ['benign', 'reconnaissance', 'initial_access', 'execution', 'persistence',
           'privilege_escalation', 'defense_evasion', 'credential_access',
           'discovery', 'command_and_control', 'exfiltration']
SEV = ['low', 'medium', 'high', 'critical']
ACTIONS = ['no_action', 'monitor', 'investigate', 'escalate', 'contain',
           'isolate_host', 'block_ip', 'disable_user', 'reset_credentials', 'quarantine_message']

def load_jsonl(p):
    return [json.loads(l) for l in open(p) if l.strip()]

def rec_text(rec):
    st = rec['state']
    if isinstance(st, dict):
        return '\n'.join(st.get('raw_log_lines') or [])
    return st  # suite 记录: state 是已拼好的文本(含头部行)

class WinDS(Dataset):
    def __init__(self, recs, tok, max_len=1024):
        self.texts = [rec_text(r) for r in recs]
        self.labels = []
        for r in recs:
            qs = r['questions']  # dict: qid -> {label, ...}
            t_lab = qs['tactic']['label']
            u_lab = qs['urgent']['label']
            s_lab = qs['severity']['label']
            a_lab = qs['action']['label']
            self.labels.append((
                TACTICS.index(t_lab),
                int(bool(u_lab)),
                int(s_lab) if isinstance(s_lab, (int, float)) else SEV.index(str(s_lab)),
                ACTIONS.index(a_lab),
            ))
        self.tok, self.max_len = tok, max_len

    def __len__(self): return len(self.texts)

    def __getitem__(self, i):
        enc = self.tok(self.texts[i], truncation=True, max_length=self.max_len,
                       padding='max_length', return_tensors='pt')
        t, u, s, a = self.labels[i]
        return enc['input_ids'][0], enc['attention_mask'][0], t, u, s, a

class MultiHead(nn.Module):
    def __init__(self, base='answerdotai/ModernBERT-base', hidden=768):
        super().__init__()
        self.enc = AutoModel.from_pretrained(base)
        self.dropout = nn.Dropout(0.1)
        self.head_t = nn.Linear(hidden, len(TACTICS))
        self.head_u = nn.Linear(hidden, 2)
        self.head_s = nn.Linear(hidden, len(SEV))
        self.head_a = nn.Linear(hidden, len(ACTIONS))

    def forward(self, ids, mask):
        h = self.enc(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        h = self.dropout(h)
        return self.head_t(h), self.head_u(h), self.head_s(h), self.head_a(h)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--train', required=True); ap.add_argument('--dev', required=True)
    ap.add_argument('--out', required=True); ap.add_argument('--epochs', type=int, default=3)
    ap.add_argument('--bs', type=int, default=16); ap.add_argument('--lr', type=float, default=2e-5)
    ap.add_argument('--model', default='answerdotai/ModernBERT-base')
    ap.add_argument('--max-len', type=int, default=1024)
    ap.add_argument('--class-weight', action='store_true', help='balanced CE: per-head inverse label frequency weights from the training split')
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    tok = AutoTokenizer.from_pretrained(args.model)
    tr = WinDS(load_jsonl(args.train), tok, args.max_len)
    dv = WinDS(load_jsonl(args.dev), tok, args.max_len)
    trl = DataLoader(tr, batch_size=args.bs, shuffle=True, num_workers=4)
    dvl = DataLoader(dv, batch_size=32, shuffle=False, num_workers=4)

    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = MultiHead(args.model).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr)
    if args.class_weight:
        # 平衡 CE：每个头按训练集标签逆频率加权 w_c = N / (K * n_c)（均值归一到 1）
        import collections
        size = [len(TACTICS), 2, len(SEV), len(ACTIONS)]
        def bw(idx, head):
            cnt = collections.Counter(int(i) for i in idx); K = len(cnt); N = sum(cnt.values())
            return torch.tensor([(N / (K * cnt[c]) if cnt.get(c, 0) > 0 else 0.0) for c in range(size[head])], dtype=torch.float32, device='cuda' if torch.cuda.is_available() else 'cpu')
        W = [bw([y[i] for y in tr.labels], i) for i in range(4)]
        print('class weights (per head):', [[round(x, 3) for x in w.tolist()] for w in W], flush=True)
        lf = [nn.CrossEntropyLoss(weight=w) for w in W]
    else:
        lf = [nn.CrossEntropyLoss()] * 4

    for ep in range(args.epochs):
        model.train(); t0 = time.time(); tot = 0.0; n = 0
        for ids, mask, t, u, s, a in trl:
            ids, mask = ids.to(dev), mask.to(dev)
            t, u, s, a = t.to(dev), u.to(dev), s.to(dev), a.to(dev)
            lt, lu, ls, la = model(ids, mask)
            loss = lf[0](lt, t) + lf[1](lu, u) + lf[2](ls, s) + lf[3](la, a)
            opt.zero_grad(); loss.backward(); opt.step()
            tot += loss.item(); n += 1
            if n % 200 == 0:
                print(f'ep{ep} step{n} loss {tot/n:.4f} {time.time()-t0:.0f}s', flush=True)

        # dev 评测
        model.eval(); hits = np.zeros(4); cnt = 0; exact = 0; probs_all = []
        with torch.no_grad():
            for ids, mask, t, u, s, a in dvl:
                lt, lu, ls, la = model(ids.to(dev), mask.to(dev))
                pt, pu, ps, pa = [torch.softmax(x, -1).detach().cpu().numpy() for x in (lt, lu, ls, la)]
                pr = [pt.argmax(1), pu.argmax(1), ps.argmax(1), pa.argmax(1)]
                y = [t.numpy(), u.numpy(), s.numpy(), a.numpy()]
                ok = [(pr[i] == y[i]) for i in range(4)]
                for i in range(4): hits[i] += ok[i].sum()
                cnt += len(t)
                exact += (ok[0] & ok[1] & ok[2] & ok[3]).sum()
                probs_all.append((pt.max(axis=1), ok[0]))  # tactic 置信度用于 ECE (numpy 数组, 同一口径)
        print(f'== ep{ep} dev: tactic {hits[0]/cnt:.4f} urgent {hits[1]/cnt:.4f} '
              f'sev {hits[2]/cnt:.4f} action {hits[3]/cnt:.4f} exact {exact/cnt:.4f}', flush=True)

    # 保存 + 最终指标(含 tactic ECE 等频15bin, 与 evaluate.py 口径一致)
    torch.save(model.state_dict(), os.path.join(args.out, 'bert_baseline.pt'))
    conf = np.concatenate([c for c, _ in probs_all]); corr = np.concatenate([o for _, o in probs_all]).astype(float)
    order = np.argsort(-conf); conf, corr = conf[order], corr[order]
    bins = np.array_split(np.arange(len(conf)), 15)
    ece = sum(abs(corr[b].mean() - conf[b].mean()) * len(b) / len(conf) for b in bins if len(b))
    metrics = {'tactic': hits[0]/cnt, 'urgent': hits[1]/cnt, 'severity': hits[2]/cnt,
               'action': hits[3]/cnt, 'exact': exact/cnt, 'tactic_ece15': float(ece)}
    json.dump(metrics, open(os.path.join(args.out, 'metrics.json'), 'w'), indent=2)
    print('FINAL', json.dumps(metrics), flush=True)

if __name__ == '__main__':
    main()
