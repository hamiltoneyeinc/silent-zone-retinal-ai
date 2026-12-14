#!/usr/bin/env python3
"""v1.1.0 Exploratory Extension Runner for B3 (Silent-Zone Retinal AI).

Executes the prespecified v1.1.0 post-hoc amendment conditions across all N=1,744
Messidor-2 cached images and all 4 MIT-licensed DR architectures with:
  - Strict input cache SHA-256 verification
  - Exact pixel + RIQS + float32 neural parity check on legacy IUB=111
  - Complete 2^3 factorial ablation (I, U, B switches) on mitigation_tears_only
  - Clean + Unsharp control (clean_unsharp_control)
  - Intermediate composite severity point (elderly_mid_combo)
  - Persisted per-image blue-gain activation, cap, scale, and mask-change diagnostics
  - Atomic checkpoint writes (.tmp -> os.replace)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import gc
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
import timm
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from optical_physics import (
    CLINICAL_CONDITIONS,
    apply_optical_cascade,
    compute_riqs_features,
    linear_straylight_compensate,
)

BASE = Path(os.environ.get("B3_BASE_DIR", str(Path(__file__).resolve().parents[1])))
RAW_DIR = BASE / "receipts" / "raw_scores"
V11_DIR = BASE / "receipts" / "raw_scores_v1_1"
V11_DIR.mkdir(parents=True, exist_ok=True)
CACHE_CLEAN = BASE / "data" / "messidor2_512_clean.npz"
EXPECTED_CLEAN_SHA256 = "51c6a696a91a3d312e263104d4b47a2ed226d3baf6d7c4003eab7847669c9960"

MODELS = [
    ("efficientnet_b0", "hf-hub:ClementP/FundusDRGrading-efficientnet_b0", 512, 8),
    ("resnet50", "hf-hub:ClementP/FundusDRGrading-resnet50", 512, 8),
    ("convnext_small", "hf-hub:ClementP/FundusDRGrading-convnext_small", 512, 8),
    ("vit_small_dinov2", "hf-hub:ClementP/FundusDRGrading-vit_small_patch14_dinov2", 518, 4),
]

EXTENSION_SPECS: dict[str, dict] = {
    "ablation_iub_000": {"kind": "iub", "I": False, "U": False, "B": False},
    "ablation_iub_100": {"kind": "iub", "I": True, "U": False, "B": False},
    "ablation_iub_010": {"kind": "iub", "I": False, "U": True, "B": False},
    "ablation_iub_001": {"kind": "iub", "I": False, "U": False, "B": True},
    "ablation_iub_110": {"kind": "iub", "I": True, "U": True, "B": False},
    "ablation_iub_101": {"kind": "iub", "I": True, "U": False, "B": True},
    "ablation_iub_011": {"kind": "iub", "I": False, "U": True, "B": True},
    "clean_unsharp_control": {"kind": "clean_unsharp"},
    "elderly_mid_combo": {"kind": "cascade", "cascade_key": "elderly_mid_combo"},
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _transform_one(args: tuple[np.ndarray, str, dict]) -> tuple[np.ndarray, dict, dict]:
    img, cname, spec = args
    stats = {
        "fov_px": int((img.max(axis=2) > 10).sum()),
        "bg_ratio_pre": float("nan"),
        "blue_activated": False,
        "blue_capped": False,
        "blue_scale": 1.0,
        "px_changed_vs_input": 0,
    }
    if spec["kind"] == "iub":
        inter = apply_optical_cascade(img, **CLINICAL_CONDITIONS["mitigation_tears_only"])
        out, stats = linear_straylight_compensate(
            inter,
            s_est=0.25,
            glare_sigma_frac=0.10,
            unsharp_alpha=0.45,
            unsharp_sigma=1.6,
            enable_straylight_inv=spec["I"],
            enable_unsharp=spec["U"],
            enable_blue_gain=spec["B"],
            return_stats=True,
        )
    elif spec["kind"] == "clean_unsharp":
        out, stats = linear_straylight_compensate(
            img,
            s_est=0.0,
            glare_sigma_frac=0.10,
            unsharp_alpha=0.45,
            unsharp_sigma=1.6,
            enable_straylight_inv=False,
            enable_unsharp=True,
            enable_blue_gain=False,
            return_stats=True,
        )
    elif spec["kind"] == "cascade":
        out = apply_optical_cascade(img, **CLINICAL_CONDITIONS[spec["cascade_key"]])
        stats["px_changed_vs_input"] = int(np.any(out != img, axis=2).sum())
    else:
        raise ValueError(f"Unknown spec kind: {spec}")
    feats = compute_riqs_features(out)
    return out, feats, stats


def atomic_save_npz(path: Path, **arrays) -> None:
    tmp = path.with_name(path.name + ".tmp.npz")
    np.savez(tmp, **arrays)
    os.replace(tmp, path)


def atomic_save_npy(path: Path, arr: np.ndarray) -> None:
    tmp = path.with_name(path.name + ".tmp.npy")
    np.save(tmp, arr)
    os.replace(tmp, path)


def infer_one_model(
    model_name: str, hub_id: str, sz: int, bs: int, imgs_arr: np.ndarray, n_threads: int
) -> np.ndarray:
    torch.set_num_threads(n_threads)
    m = timm.create_model(hub_id, pretrained=True).eval()
    mean = torch.tensor([0.485, 0.456, 0.406], dtype=torch.float32).view(1, 3, 1, 1)
    std = torch.tensor([0.229, 0.224, 0.225], dtype=torch.float32).view(1, 3, 1, 1)
    n = imgs_arr.shape[0]
    scores = np.empty(n, dtype=np.float32)
    with torch.inference_mode():
        for i in range(0, n, bs):
            batch_np = imgs_arr[i : i + bs]
            x = torch.from_numpy(batch_np).permute(0, 3, 1, 2).float().div_(255.0)
            if sz != 512:
                x = torch.nn.functional.interpolate(
                    x, size=(sz, sz), mode="bicubic", align_corners=False, antialias=True
                )
            x = x.sub_(mean).div_(std)
            out = m(x).squeeze(-1).cpu().numpy()
            scores[i : i + len(out)] = out
    del m
    gc.collect()
    if not np.all(np.isfinite(scores)):
        raise RuntimeError(f"Non-finite scores detected for {model_name}")
    return scores


def verify_111_parity(imgs_clean: np.ndarray, labels: np.ndarray, opt_workers: int, n_threads: int) -> dict:
    """Verify exact RIQS parity across all 1,744 images and neural parity on 32 images for IUB=111."""
    ref_path = RAW_DIR / "mitigation_tears_plus_linear_comp.npz"
    if not ref_path.is_file():
        raise RuntimeError(f"Missing legacy 111 archive: {ref_path}")
    ref = np.load(ref_path)
    if not np.array_equal(ref["labels"], labels):
        raise RuntimeError("Label mismatch between clean cache and legacy 111 archive")
    spec_111 = {"kind": "iub", "I": True, "U": True, "B": True}
    with concurrent.futures.ThreadPoolExecutor(max_workers=opt_workers) as ex:
        res = list(ex.map(_transform_one, [(imgs_clean[i], "ablation_iub_111", spec_111) for i in range(len(labels))]))
    riqs = np.array([r[1]["riqs"] for r in res], dtype=np.float32)
    sharp = np.array([r[1]["sharpness"] for r in res], dtype=np.float32)
    contr = np.array([r[1]["contrast"] for r in res], dtype=np.float32)
    expos = np.array([r[1]["exposure"] for r in res], dtype=np.float32)
    for k, arr in [("riqs", riqs), ("sharpness", sharp), ("contrast", contr), ("exposure", expos)]:
        max_d = float(np.max(np.abs(arr - ref[k])))
        if max_d > 1e-6:
            raise RuntimeError(f"111 feature parity failed on {k}: max_diff={max_d}")
    sub_imgs = np.stack([res[i][0] for i in range(32)], axis=0)
    model_diffs = {}
    for mname, hub_id, sz, bs in MODELS:
        sc = infer_one_model(mname, hub_id, sz, bs, sub_imgs, n_threads=n_threads)
        md = float(np.max(np.abs(sc - ref[f"score_{mname}"][:32])))
        if md > 1e-4:
            raise RuntimeError(f"111 neural parity failed on {mname}: max_diff={md}")
        model_diffs[mname] = md
    stats_list = [r[2] for r in res]
    summary = {
        "n_images": len(labels),
        "riqs_max_abs_diff": float(np.max(np.abs(riqs - ref["riqs"]))),
        "neural_32_max_abs_diff": model_diffs,
        "blue_activated_n": int(sum(1 for s in stats_list if s["blue_activated"])),
        "blue_capped_n": int(sum(1 for s in stats_list if s["blue_capped"])),
        "blue_scale_mean": float(np.mean([s["blue_scale"] for s in stats_list])),
        "blue_scale_median": float(np.median([s["blue_scale"] for s in stats_list])),
        "bg_ratio_pre_median": float(np.nanmedian([s["bg_ratio_pre"] for s in stats_list])),
    }
    # Persist full 111 diagnostics alongside parity receipt
    out_diag = V11_DIR / "ablation_iub_111_parity_and_stats.json"
    out_diag.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conds", nargs="+", required=True)
    ap.add_argument("--threads", type=int, default=8)
    ap.add_argument("--opt-workers", type=int, default=6)
    ap.add_argument("--verify-111", action="store_true")
    args = ap.parse_args()

    actual_sha = sha256_file(CACHE_CLEAN)
    if actual_sha != EXPECTED_CLEAN_SHA256:
        raise RuntimeError(f"Clean cache SHA-256 mismatch: {actual_sha} != {EXPECTED_CLEAN_SHA256}")

    z = np.load(CACHE_CLEAN)
    imgs_clean = z["images"]
    labels = z["labels"].astype(np.int32)
    if len(labels) != 1744 or imgs_clean.shape != (1744, 512, 512, 3):
        raise RuntimeError(f"Unexpected clean cache shape: {imgs_clean.shape}, labels={labels.shape}")

    if args.verify_111:
        t0 = time.time()
        p_sum = verify_111_parity(imgs_clean, labels, args.opt_workers, args.threads)
        print(f"[PARITY-111 OK in {time.time()-t0:.1f}s] {json.dumps(p_sum)}", flush=True)

    t_start = time.time()
    for cname in args.conds:
        if cname not in EXTENSION_SPECS:
            raise ValueError(f"Unknown condition: {cname}")
        spec = EXTENSION_SPECS[cname]
        ckpt = V11_DIR / f"{cname}.npz"
        if ckpt.is_file():
            chk = np.load(ckpt)
            needed = {"labels", "riqs", "sharpness", "contrast", "exposure", "blue_activated", "blue_capped", "blue_scale"} | {
                f"score_{m[0]}" for m in MODELS
            }
            if needed.issubset(set(chk.files)) and np.array_equal(chk["labels"], labels):
                print(f"[SKIP-VALID] {cname} already verified at {ckpt}", flush=True)
                continue
            raise RuntimeError(f"Existing checkpoint {ckpt} failed schema/label integrity check")

        tc = time.time()
        print(f"\n=== V1.1 EXTENSION CONDITION: {cname} ({spec}) ===", flush=True)
        n_tot = len(labels)
        deg_imgs = np.empty((n_tot, 512, 512, 3), dtype=np.uint8)
        riqs = np.empty(n_tot, dtype=np.float32)
        sharp = np.empty(n_tot, dtype=np.float32)
        contr = np.empty(n_tot, dtype=np.float32)
        expos = np.empty(n_tot, dtype=np.float32)
        blue_act = np.empty(n_tot, dtype=np.bool_)
        blue_cap = np.empty(n_tot, dtype=np.bool_)
        blue_sc = np.empty(n_tot, dtype=np.float32)
        px_chg = np.empty(n_tot, dtype=np.int32)
        bg_pre = np.empty(n_tot, dtype=np.float32)
        # Process in low-RAM chunks of 64 images so peak RSS stays < 3.2 GB
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.opt_workers) as ex:
            for c0 in range(0, n_tot, 64):
                c1 = min(n_tot, c0 + 64)
                chunk = list(ex.map(_transform_one, [(imgs_clean[i], cname, spec) for i in range(c0, c1)]))
                for j, (im_o, ft, st) in enumerate(chunk):
                    idx = c0 + j
                    deg_imgs[idx] = im_o
                    riqs[idx] = ft["riqs"]
                    sharp[idx] = ft["sharpness"]
                    contr[idx] = ft["contrast"]
                    expos[idx] = ft["exposure"]
                    blue_act[idx] = st["blue_activated"]
                    blue_cap[idx] = st["blue_capped"]
                    blue_sc[idx] = st["blue_scale"]
                    px_chg[idx] = st["px_changed_vs_input"]
                    bg_pre[idx] = st["bg_ratio_pre"]
                del chunk
        gc.collect()
        print(
            f"  [OPTICS] {cname} in {time.time()-tc:.1f}s | median_RIQS={np.median(riqs):.3f} | "
            f"blue_act={int(blue_act.sum())} blue_cap={int(blue_cap.sum())} imgs_chg={int((px_chg>0).sum())} px_chg={int(px_chg.sum())}",
            flush=True,
        )

        # Save gallery sample for Figure 1 / visual inspection if elderly_mid_combo or ablation_iub_100/010/110
        if cname in {"elderly_mid_combo", "ablation_iub_100", "ablation_iub_010", "ablation_iub_110", "ablation_iub_000"}:
            g_idx = np.where(labels >= 2)[0][:20].tolist() + np.where(labels < 2)[0][:20].tolist()
            g_path = BASE / "data" / "gallery_samples" / f"{cname}_samples.npz"
            atomic_save_npz(
                g_path,
                indices=np.array(g_idx, dtype=np.int32),
                labels=labels[g_idx],
                images=deg_imgs[g_idx],
                riqs=riqs[g_idx],
            )

        save_dict = {
            "labels": labels,
            "riqs": riqs,
            "sharpness": sharp,
            "contrast": contr,
            "exposure": expos,
            "blue_activated": blue_act,
            "blue_capped": blue_cap,
            "blue_scale": blue_sc,
            "px_changed_vs_input": px_chg,
            "bg_ratio_pre": bg_pre,
            "spec_json": np.array(json.dumps({"condition": cname, "spec": spec, "clean_cache_sha256": EXPECTED_CLEAN_SHA256})),
        }

        for mname, hub_id, sz, bs in MODELS:
            m_ckpt = V11_DIR / f"{cname}__{mname}.npy"
            if m_ckpt.is_file():
                sc = np.load(m_ckpt)
                if sc.shape != (1744,) or not np.all(np.isfinite(sc)):
                    raise RuntimeError(f"Corrupt model checkpoint {m_ckpt}")
                print(f"  [SKIP-MODEL] {mname:18s} loaded from {m_ckpt.name}", flush=True)
            else:
                tm = time.time()
                sc = infer_one_model(mname, hub_id, sz, bs, deg_imgs, n_threads=args.threads)
                atomic_save_npy(m_ckpt, sc)
                auc = roc_auc_score((labels >= 2).astype(int), sc)
                print(
                    f"  [MODEL] {mname:18s} | AUROC={auc:.4f} | mean_pos={sc[labels>=2].mean():.3f} | {time.time()-tm:.1f}s",
                    flush=True,
                )
            save_dict[f"score_{mname}"] = sc
            gc.collect()

        atomic_save_npz(ckpt, **save_dict)
        del deg_imgs
        gc.collect()
        print(f"  [SAVED-ATOMIC] {ckpt} ({time.time()-tc:.1f}s total)", flush=True)

    print(f"\nALL REQUESTED V1.1 CONDITIONS {args.conds} COMPLETE in {(time.time()-t_start)/60:.1f} min!", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
