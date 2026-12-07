#!/usr/bin/env python3
"""Training-loss curves for the four ORACLE lines (Figure: fig:loss).

Data sources (first-hand experiment logs):
  Kev-4B   : T1-KEV4B/round3-v3/train2.log          ("epN step s/N loss x ..." every 10 steps)
  Kev-0.8B : T2-KEV08/train-log/train2.log          (same format)
  NanoJev  : EVAL/LOSS-LOGS/nanokev-loss.jsonl      (step, loss)
  laya     : EVAL/LOSS-LOGS/laya-loss.jsonl         (step, loss_ce, reward)
EMA: alpha=0.02 (calibrated: terminal EMA reward .252 ~ caption "≈0.26",
      Kev-4B .196 ~ "≈0.19", Kev-0.8B .678 ~ "≈0.7", NanoJev 1.32 ~ "≈1.4").
Output: journal-template/figures/train-loss-curves.{pdf,png} (vector PDF for the manuscript).
"""
import json, re
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

O = Path('<repo>')
OUT = Path('<home>/Mypaper/PDM4SecAgent/journal-template/figures/train-loss-curves')
ALPHA = 0.02
plt.rcParams.update({'font.size': 9, 'pdf.fonttype': 42, 'ps.fonttype': 42,
                     'axes.grid': True, 'grid.alpha': 0.25})

def kev_loss(path):
    pts = []
    for line in open(path):
        m = re.search(r'ep\d+ step (\d+)/\d+ loss ([\d.]+)', line)
        if m:
            pts.append((int(m.group(1)), float(m.group(2))))
    return pts

def ema(xs, a=ALPHA):
    e, out = None, []
    for x in xs:
        e = x if e is None else a * x + (1 - a) * e
        out.append(e)
    return out

def load_jsonl(p):
    return [json.loads(l) for l in open(p)]

k4 = kev_loss(O / 'T1-KEV4B/round3-v3/train2.log')
k8 = kev_loss(O / 'T2-KEV08/train-log/train2.log')
nj = load_jsonl(O / 'EVAL/LOSS-LOGS/nanokev-loss.jsonl')
ly = load_jsonl(O / 'EVAL/LOSS-LOGS/laya-loss.jsonl')
assert len(k4) > 300 and len(k8) > 300 and len(nj) == 1400 and len(ly) > 7000, 'unexpected log sizes'

NAVY, LIGHT, GREEN = '#1f4e9c', '#a9c4e8', '#2e9e4f'

def single(ax, steps, loss, title):
    ax.plot(steps, loss, color=LIGHT, lw=0.6, label='per-step')
    ax.plot(steps, ema(loss), color=NAVY, lw=2.0, label='EMA')
    ax.set_title(title, fontsize=10)
    ax.set_xlabel('step'); ax.set_ylabel('training loss')
    ax.legend(loc='upper right', fontsize=8, framealpha=0.9)

fig, axes = plt.subplots(2, 2, figsize=(9.5, 7.4), dpi=300)
# (a) Kev-4B
single(axes[0, 0], [s for s, _ in k4], [l for _, l in k4], 'ORACLE Kev-4B (pointer CE)')
# (b) Kev-0.8B
single(axes[0, 1], [s for s, _ in k8], [l for _, l in k8], 'ORACLE Kev-0.8B (pointer CE)')
# (c) laya RLCD: CE (left) + reward (right)
ax = axes[1, 0]
steps = [r['step'] for r in ly]; ce = [r['loss_ce'] for r in ly]; rw = [r['reward'] for r in ly]
ax.fill_between(steps, 0, ce, color=LIGHT, alpha=0.55, lw=0, label='CE (per-step)')
ax.plot(steps, ema(ce), color=NAVY, lw=2.0, label='CE (EMA)')
ax.set_title('ORACLE laya-421M (RLCD: CE term + reward)', fontsize=10)
ax.set_xlabel('step'); ax.set_ylabel('training loss (CE term)')
ax.set_ylim(0, 5)  # clip rare per-step spikes; the EMA band carries the message
ax2 = ax.twinx()
ax2.plot(steps, ema(rw), color=GREEN, lw=2.0, label='reward (EMA)')
ax2.set_ylabel('reward', color=GREEN); ax2.tick_params(axis='y', colors=GREEN)
ax2.grid(False)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc='center right', fontsize=8, framealpha=0.95)
# (d) NanoJev
single(axes[1, 1], [r['step'] for r in nj], [r['loss'] for r in nj], 'ORACLE NanoJev-0.6B (SFT gold-CE)')
fig.tight_layout()
for ext in ('pdf', 'png'):
    fig.savefig(OUT.with_suffix('.' + ext), bbox_inches='tight')
    print('wrote', OUT.with_suffix('.' + ext))
# terminal EMA values for the record
print(f'EMA(alpha={ALPHA}) terminal: kev4B={ema([l for _, l in k4])[-1]:.3f} '
      f'kev0.8B={ema([l for _, l in k8])[-1]:.3f} nanojev={ema([r["loss"] for r in nj])[-1]:.3f} '
      f'laya_reward={ema(rw)[-1]:.3f} laya_ce={ema(ce)[-1]:.3f}')
