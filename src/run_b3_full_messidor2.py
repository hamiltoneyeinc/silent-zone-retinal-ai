#!/usr/bin/env python3
"""Full N=1,744 Messidor-2 Silent-Zone Retinal AI Benchmark across 4 Zero-Leakage Architectures.

Evaluates ALL 1,744 real clinical Messidor-2 fundus images across 8 linear-light optical
conditions and 4 distinct MIT-licensed pretrained architectures (ResNet-50, ConvNeXt-Small,
EfficientNet-B0, DINOv2-ViT-Small), checkpointing per-exam model scores & RIQS metrics after
each condition to receipts/raw_scores/.
"""
from __future__ import annotations

import concurrent.futures
import io
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import torch
import timm
import torchvision.transforms as T
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from optical_physics import (
    CLINICAL_CONDITIONS,
    apply_optical_cascade,
    compute_riqs_features,
    crop_fundus_square,
    linear_straylight_compensate,
)

BASE = Path(os.environ.get("B3_BASE_DIR", str(Path(__file__).resolve().parents[1])))
RAW_DIR = BASE / "receipts" / "raw_scores"
RAW_DIR.mkdir(parents=True, exist_ok=True)
CACHE_CLEAN = BASE / "data" / "messidor2_512_clean.npz"

MODELS = [
    ("efficientnet_b0", "hf-hub:ClementP/FundusDRGrading-efficientnet_b0", 512, 8),
    ("resnet50", "hf-hub:ClementP/FundusDRGrading-resnet50", 512, 8),
    ("convnext_small", "hf-hub:ClementP/FundusDRGrading-convnext_small", 512, 8),
    ("vit_small_dinov2", "hf-hub:ClementP/FundusDRGrading-vit_small_patch14_dinov2", 518, 4),
]

CONDITIONS = [
    "clean",
    "tear_prebreakup_p11",
    "cataract_mod_s30",
    "miosis_defocus_1d",
    "elderly_mild_combo",
    "elderly_mod_combo",
    "mitigation_tears_only",
    "mitigation_tears_plus_linear_comp",
]


def _worker_crop(raw_bytes: bytes) -> np.ndarray:
    return crop_fundus_square(Image.open(io.BytesIO(raw_bytes)), 512)


def _worker_degrade_and_riqs(args: tuple[np.ndarray, str]) -> tuple[np.ndarray, float, float, float, float]:
    img, cname = args
    if cname == "clean":
        out = img
    elif cname == "mitigation_tears_plus_linear_comp":
        # Clinical artificial tears remove tear blur; linear-light straylight inversion compensates cataract
        inter = apply_optical_cascade(img, **CLINICAL_CONDITIONS["mitigation_tears_only"])
        out = linear_straylight_compensate(inter, s_est=0.25, glare_sigma_frac=0.10, unsharp_alpha=0.45)
    else:
        out = apply_optical_cascade(img, **CLINICAL_CONDITIONS[cname])
    f = compute_riqs_features(out)
    return out, f["riqs"], f["sharpness"], f["contrast"], f["exposure"]


def load_or_build_clean_cache() -> tuple[np.ndarray, np.ndarray]:
    if CACHE_CLEAN.exists():
        z = np.load(CACHE_CLEAN)
        return z["images"], z["labels"]
    t0 = time.time()
    files = sorted((BASE / "data" / "messidor2" / "data").glob("*.parquet"))
    raw_list, labels = [], []
    for lp in files:
        tbl = pq.read_table(lp)
        for im, lb in zip(tbl["image"].to_pylist(), tbl["label"].to_pylist()):
            raw_list.append(im["bytes"])
            labels.append(int(lb))
    print(f"[CACHE] Cropping & resizing {len(raw_list)} Messidor-2 clinical images to 512x512 (16 workers)...", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=16) as ex:
        imgs = list(ex.map(_worker_crop, raw_list, chunksize=32))
    imgs_arr = np.stack(imgs, axis=0)
    lbl_arr = np.array(labels, dtype=np.int32)
    np.savez(CACHE_CLEAN, images=imgs_arr, labels=lbl_arr)
    print(f"[CACHE] Saved {CACHE_CLEAN} shape={imgs_arr.shape} in {time.time()-t0:.1f}s", flush=True)
    return imgs_arr, lbl_arr


def infer_one_model(model_name: str, hub_id: str, sz: int, bs: int, imgs_arr: np.ndarray, n_threads: int = 16) -> np.ndarray:
    torch.set_num_threads(n_threads)
    m = timm.create_model(hub_id, pretrained=True).eval()
    mean = torch.tensor([0.485, 0.456, 0.406], dtype=torch.float32).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225], dtype=torch.float32).view(1, 3, 1, 1)
    n = imgs_arr.shape[0]
    scores = np.empty(n, dtype=np.float32)
    with torch.inference_mode():
        for i in range(0, n, bs):
            batch_np = imgs_arr[i:i+bs]  # (B, 512, 512, 3) uint8
            x = torch.from_numpy(batch_np).permute(0, 3, 1, 2).float().div_(255.0)
            if sz != 512:
                x = torch.nn.functional.interpolate(x, size=(sz, sz), mode="bicubic", align_corners=False, antialias=True)
            x = x.sub_(mean).div_(std)
            out = m(x).squeeze(-1).cpu().numpy()
            scores[i:i+len(out)] = out
    return scores


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--conds", nargs="*", default=CONDITIONS)
    ap.add_argument("--threads", type=int, default=16)
    ap.add_argument("--opt-workers", type=int, default=8)
    args = ap.parse_args()

    t_start = time.time()
    imgs_clean, labels = load_or_build_clean_cache()
    n = len(labels)
    assert n == 1744, f"Expected 1744 Messidor-2 exams, got {n}"
    print(f"[RUN] Starting N={n} Messidor-2 audit for {args.conds} (threads={args.threads})", flush=True)

    # Save exact 40-exam visual gallery (clean + degraded arrays) for Figure 1 & 100-exam clinician packet
    gallery_indices = np.where(labels >= 2)[0][:20].tolist() + np.where(labels < 2)[0][:20].tolist()
    gallery_dir = BASE / "data" / "gallery_samples"
    gallery_dir.mkdir(parents=True, exist_ok=True)

    for cname in args.conds:
        ckpt = RAW_DIR / f"{cname}.npz"
        if ckpt.exists():
            print(f"[SKIP] {cname} already checkpointed at {ckpt}", flush=True)
            continue
        tc = time.time()
        print(f"\n=== CONDITION: {cname} ===", flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.opt_workers) as ex:
            res = list(ex.map(_worker_degrade_and_riqs, [(imgs_clean[i], cname) for i in range(n)]))
        deg_imgs = np.stack([r[0] for r in res], axis=0)
        riqs = np.array([r[1] for r in res], dtype=np.float32)
        sharp = np.array([r[2] for r in res], dtype=np.float32)
        contr = np.array([r[3] for r in res], dtype=np.float32)
        expos = np.array([r[4] for r in res], dtype=np.float32)
        print(f"  [OPTICS] {cname} degraded + RIQS in {time.time()-tc:.1f}s (median RIQS={np.median(riqs):.3f})", flush=True)

        # Save small visual samples for manuscript figures & blinded clinician gradability packet
        np.savez_compressed(
            gallery_dir / f"{cname}_samples.npz",
            indices=np.array(gallery_indices, dtype=np.int32),
            labels=labels[gallery_indices],
            images=deg_imgs[gallery_indices],
            riqs=riqs[gallery_indices],
        )

        # Run all 4 models on this condition's 1,744 degraded images (atomic per-model checkpointing!)
        import gc
        save_dict = {
            "labels": labels,
            "riqs": riqs,
            "sharpness": sharp,
            "contrast": contr,
            "exposure": expos,
        }
        for mname, hub_id, sz, bs in MODELS:
            m_ckpt = RAW_DIR / f"{cname}__{mname}.npy"
            if m_ckpt.exists():
                sc = np.load(m_ckpt)
                print(f"  [SKIP-MODEL] {mname:18s} loaded from {m_ckpt.name}", flush=True)
            else:
                tm = time.time()
                sc = infer_one_model(mname, hub_id, sz, bs, deg_imgs, n_threads=args.threads)
                np.save(m_ckpt, sc)
                from sklearn.metrics import roc_auc_score
                auc = roc_auc_score((labels >= 2).astype(int), sc)
                print(f"  [MODEL] {mname:18s} | AUROC={auc:.4f} | mean_pos={sc[labels>=2].mean():.3f} mean_neg={sc[labels<2].mean():.3f} | {time.time()-tm:.1f}s", flush=True)
            save_dict[f"score_{mname}"] = sc
            gc.collect()

        np.savez(ckpt, **save_dict)
        del deg_imgs, res
        gc.collect()
        print(f"  [SAVED] {ckpt} (total cond time: {time.time()-tc:.1f}s)", flush=True)

    print(f"\nSELECTED CONDITIONS {args.conds} COMPLETE in {(time.time()-t_start)/60:.1f} min!", flush=True)


if __name__ == "__main__":
    main()
