#!/usr/bin/env python3
"""train_laya_rlcd.py — single-GPU RLCD fine-tune of laya on oracle-v1 suite.

Adapted from the official notebook cell 8 (train_ddp.py, 2xT4 Kaggle) to single-GPU A800:
- DDP removed (world_size 1, torchrun-free)
- bf16 autocast (A800) instead of fp16 GradScaler
- head_max_len 512 / max_len 1024 per §9.2 high-cardinality options (11-class tactic)
- calib holdout from oracle-v1 calibration slice questions

Usage: python3 train_laya_rlcd.py <model_dir> <items.pt> <calib_items.pt> <output_dir>
"""
import os, sys, time, json, random
import numpy as np
import torch
from safetensors.torch import load_file, save_file
from transformers import AutoTokenizer
sys.path.insert(0, "<home>/laya")
from laya.common import build_model, proper_reward, QTYPES

LOG = open(os.environ.get("TRAIN_LOG", "train_inner.log"), "a")

def log(*a):
    msg = " ".join(str(x) for x in a)
    print(msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def collate_train_batch(items, pad_id):
    n, L = len(items), max(len(it["ids"]) for it in items)
    kmax = max(len(it["markers"]) for it in items)
    ids = torch.full((n, L), pad_id, dtype=torch.long)
    att = torch.zeros((n, L), dtype=torch.long)
    mpos = torch.zeros((n, kmax), dtype=torch.long)
    mmask = torch.zeros((n, kmax), dtype=torch.bool)
    target = torch.zeros((n, kmax), dtype=torch.float32)
    for i, it in enumerate(items):
        ids[i, : len(it["ids"])] = torch.tensor(it["ids"])
        att[i, : len(it["ids"])] = 1
        k = len(it["markers"])
        mpos[i, :k] = torch.tensor(it["markers"])
        mmask[i, :k] = True
        target[i, : len(it["target"])] = torch.tensor(it["target"], dtype=torch.float32)
    return {
        "input_ids": ids, "attention_mask": att, "marker_pos": mpos, "marker_mask": mmask,
        "target": target,
        "qtype": torch.tensor([it["qtype"] for it in items]),
        "label": torch.tensor([it["label"] for it in items]),
    }


def fit_one_temp(sel):
    if len(sel) < 10:
        return 1.0
    kmax = max(len(z) for z, _ in sel)
    Z = torch.full((len(sel), kmax), -1e4)
    T = torch.zeros((len(sel), kmax))
    for i, (z, t) in enumerate(sel):
        Z[i, : len(z)] = torch.tensor(z)
        T[i, : len(t)] = torch.tensor(t, dtype=torch.float32)
    log_t = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([log_t], lr=0.1, max_iter=100)
    def closure():
        opt.zero_grad()
        loss = -(T * torch.log_softmax(Z / log_t.exp(), -1)).sum(-1).mean()
        loss.backward()
        return loss
    opt.step(closure)
    return float(torch.clamp(log_t.exp(), 0.1, 10.0).item())


def main():
    model_dir, items_path, calib_path, output_dir = sys.argv[1:5]

    with open(os.path.join(model_dir, "rl_agent_config.json")) as f:
        cfg = json.load(f)
    cfg["gradient_checkpointing"] = True
    cfg["max_tokens_per_batch"] = 4096
    cfg["max_len"] = 1024
    cfg["head_max_len"] = 512

    tok = AutoTokenizer.from_pretrained(os.path.join(model_dir, "tokenizer"))
    model = build_model(cfg, encoder_dir=os.path.join(model_dir, "encoder"))

    weights = load_file(os.path.join(model_dir, "model.safetensors"))
    model.load_state_dict(weights, strict=True)

    model.encoder.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.head_checkpointing = True
    device = torch.device("cuda:0")
    model.to(device)
    model.train()

    train_items = torch.load(items_path, weights_only=False)
    calib_items = torch.load(calib_path, weights_only=False)

    EPOCHS = 4
    MICRO_BATCH = 8
    GRAD_ACCUM = 8   # single GPU: effective batch 64 = official 8*2*4
    GROUP_SIZE = 4
    LR_ENCODER = 2.5e-5
    LR_HEAD = 1.0e-4
    SIGMA_START = 0.4
    SIGMA_END = 0.1

    enc_params = [p for n, p in model.named_parameters() if "encoder." in n]
    head_params = [p for n, p in model.named_parameters() if "encoder." not in n]
    optimizer = torch.optim.AdamW([
        {"params": enc_params, "lr": LR_ENCODER},
        {"params": head_params, "lr": LR_HEAD},
    ], weight_decay=0.01)

    total_updates = (len(train_items) // (MICRO_BATCH * GRAD_ACCUM)) * EPOCHS
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=max(1, total_updates), eta_min=1e-6)

    log(f"start: {len(train_items)} train items, {len(calib_items)} calib items, {EPOCHS} epochs, {total_updates} updates planned")
    log(f"params: micro={MICRO_BATCH} accum={GRAD_ACCUM} lr_enc={LR_ENCODER} lr_head={LR_HEAD} max_len={cfg['max_len']} head_max_len={cfg['head_max_len']}")
    t0 = time.time()
    peak_vram = 0.0

    for epoch in range(EPOCHS):
        random.seed(42 + epoch)
        random.shuffle(train_items)
        epoch_loss, n_batches = 0.0, 0
        optimizer.zero_grad(set_to_none=True)
        accum_step = 0

        progress = epoch / max(1, EPOCHS - 1)
        sigma = SIGMA_START + (SIGMA_END - SIGMA_START) * progress

        for b_idx in range(0, len(train_items), MICRO_BATCH):
            chunk = train_items[b_idx:b_idx + MICRO_BATCH]
            if not chunk:
                continue
            batch = collate_train_batch(chunk, tok.pad_token_id)

            with torch.autocast("cuda", dtype=torch.bfloat16):
                logits, act = model(
                    batch["input_ids"].to(device), batch["attention_mask"].to(device),
                    batch["marker_pos"].to(device), batch["marker_mask"].to(device),
                    batch["qtype"].to(device),
                )
            logits = logits.float()
            mask = batch["marker_mask"].to(device)
            k = mask.sum(-1, keepdim=True).float()
            target = batch["target"].to(device)

            eps = torch.randn((GROUP_SIZE,) + logits.shape, device=device) * sigma * mask
            eps = (eps - eps.sum(-1, keepdim=True) / k) * mask
            z = logits.detach().unsqueeze(0) + eps
            q = torch.softmax(z.masked_fill(~mask, -1e4), -1)

            with torch.no_grad():
                r = proper_reward(q, target.unsqueeze(0), batch["qtype"].to(device), mask, w_sph=0.75, w_rps=1.0)
                adv = r - r.mean(0, keepdim=True)
                adv = adv / (adv.std() + 1e-6)

            logp = -(((z - logits.unsqueeze(0)) ** 2) * mask).sum(-1) / (2 * sigma ** 2)
            loss_rl = -(adv * logp).mean()
            loss_ce = -(target * torch.log_softmax(logits.masked_fill(~mask, -1e4), -1)).sum(-1).mean()
            loss = (loss_rl + 1.0 * loss_ce) / GRAD_ACCUM + 0.0 * act.sum()

            loss.backward()
            accum_step += 1

            if accum_step % GRAD_ACCUM == 0 or (b_idx + MICRO_BATCH) >= len(train_items):
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                optimizer.step()
                scheduler.step()
                optimizer.zero_grad(set_to_none=True)

            epoch_loss += loss.item() * GRAD_ACCUM
            n_batches += 1
            peak_vram = max(peak_vram, torch.cuda.max_memory_allocated() / 1e9)

            if n_batches % 100 == 0:
                cur_lr = scheduler.get_last_lr()[0]
                log(f"epoch {epoch+1}/{EPOCHS} step {n_batches}/{len(train_items)//MICRO_BATCH} loss {loss.item()*GRAD_ACCUM:.4f} reward {r.mean().item():.3f} lr {cur_lr:.2e} vram {peak_vram:.1f}GB elapsed {time.time()-t0:.0f}s")

        log(f"=== EPOCH {epoch+1}/{EPOCHS} done in {time.time()-t0:.0f}s avg_loss {epoch_loss/max(1,n_batches):.4f} peak_vram {peak_vram:.1f}GB")

        ckpt_dir = os.path.join(output_dir, f"checkpoint_epoch{epoch+1}")
        os.makedirs(ckpt_dir, exist_ok=True)
        sd = {kk: v.half().contiguous().cpu() for kk, v in model.state_dict().items()}
        save_file(sd, os.path.join(ckpt_dir, "model.safetensors"))
        model.encoder.config.save_pretrained(os.path.join(ckpt_dir, "encoder"))
        tok.save_pretrained(os.path.join(ckpt_dir, "tokenizer"))
        with open(os.path.join(ckpt_dir, "checkpoint_meta.json"), "w") as f:
            json.dump({"epoch": epoch + 1, "total_epochs": EPOCHS,
                       "avg_loss": epoch_loss / max(1, n_batches),
                       "peak_vram_gb": peak_vram, "train_seconds": time.time() - t0}, f, indent=2)
        log(f"saved checkpoint {ckpt_dir}")

    # temperature calibration on held-out calib items (oracle-v1 calibration slice)
    log("fitting calibration temperatures on oracle-v1 calibration slice ...")
    model.eval()
    calib_preds = []
    with torch.no_grad():
        for c_idx in range(0, len(calib_items), 16):
            c_chunk = calib_items[c_idx:c_idx + 16]
            cb = collate_train_batch(c_chunk, tok.pad_token_id)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                l_sub, _ = model(cb["input_ids"].to(device), cb["attention_mask"].to(device),
                                 cb["marker_pos"].to(device), cb["marker_mask"].to(device),
                                 cb["qtype"].to(device))
            l_np = l_sub.float().cpu().numpy()
            for rr, it in enumerate(c_chunk):
                kk = len(it["markers"])
                calib_preds.append((it["qtype"], l_np[rr, :kk], it["target"]))

    fitted_temps = [1.2, 1.2, 1.2]
    try:
        for qt in range(3):
            sel = [(z, t) for q_type, z, t in calib_preds if q_type == qt]
            if sel:
                fitted_temps[qt] = fit_one_temp(sel)
        log("fitted temps (choice, score, noul): " + str([round(t, 3) for t in fitted_temps]))
    except Exception as e:
        log("temperature fitting fallback: " + str(e))

    os.makedirs(output_dir, exist_ok=True)
    sd = {kk: v.half().contiguous().cpu() for kk, v in model.state_dict().items()}
    save_file(sd, os.path.join(output_dir, "model.safetensors"))
    model.encoder.config.save_pretrained(os.path.join(output_dir, "encoder"))
    tok.save_pretrained(os.path.join(output_dir, "tokenizer"))
    cfg["fine_tuned"] = True
    cfg["model_name"] = "laya-oracle-v1-r-lcd"
    cfg["max_len"] = 1024
    cfg["head_max_len"] = 512
    cfg["head_max_len_train"] = 512
    cfg["temperature"] = fitted_temps
    cfg.pop("temperature_by_options", None)
    with open(os.path.join(output_dir, "rl_agent_config.json"), "w") as f:
        json.dump(cfg, f, indent=2)
    with open(os.path.join(output_dir, "training_summary.json"), "w") as f:
        json.dump({"final_loss": epoch_loss / max(1, n_batches), "epochs": EPOCHS,
                   "train_seconds": time.time() - t0, "peak_vram_gb": peak_vram,
                   "temperatures": fitted_temps, "n_train": len(train_items),
                   "n_calib": len(calib_items)}, f, indent=2)
    log(f"DONE saved {output_dir} in {(time.time()-t0)/60:.1f} min, peak vram {peak_vram:.1f} GB")


if __name__ == "__main__":
    main()
