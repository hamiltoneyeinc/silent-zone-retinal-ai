#!/usr/bin/env python3
"""Physically calibrated linear-light anterior-segment optical degradation & RIQS quality gate.

All PSF convolutions, CIE cataract straylight veiling, lens chromatic absorption, and pupil
vignetting execute strictly in linear radiometric irradiance (IEC 61966-2-1 sRGB <-> linear)
within the detected circular retinal field-of-view (FOV) mask so black camera borders do not
contaminate intraocular scatter.
"""
from __future__ import annotations

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, sobel, binary_erosion


def srgb_to_linear(img_u8: np.ndarray) -> np.ndarray:
    v = img_u8.astype(np.float32) / 255.0
    return np.where(v <= 0.04045, v / 12.92, np.power((v + 0.055) / 1.055, 2.4)).astype(np.float32)


def linear_to_srgb_u8(lin: np.ndarray) -> np.ndarray:
    lin = np.clip(lin, 0.0, 1.0)
    v = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)
    return np.clip(np.round(v * 255.0), 0, 255).astype(np.uint8)


def crop_fundus_square(pil_img: Image.Image, target_size: int = 512) -> np.ndarray:
    """Tightly crop around the circular fundus FOV and resize to square uint8 RGB."""
    arr = np.asarray(pil_img.convert("RGB"))
    gray = arr.max(axis=2)
    mask = gray > 12
    if mask.mean() > 0.05:
        ys, xs = np.where(mask)
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        arr = arr[y0:y1, x0:x1]
    im = Image.fromarray(arr).resize((target_size, target_size), Image.Resampling.BICUBIC)
    return np.asarray(im, dtype=np.uint8)


def fundus_fov_mask(img_u8: np.ndarray, erode_px: int = 6) -> np.ndarray:
    gray = img_u8.max(axis=2)
    m = gray > 10
    if erode_px > 0 and m.sum() > 2000:
        m = binary_erosion(m, iterations=erode_px)
    return m


def _masked_gaussian(lin: np.ndarray, mask_f: np.ndarray, sigma) -> np.ndarray:
    """Normalized Gaussian convolution restricted to retinal FOV (prevents black-border bleed)."""
    denom = gaussian_filter(mask_f, sigma=sigma, mode="nearest")
    denom = np.maximum(denom, 1e-4)
    out = np.empty_like(lin)
    for c in range(3):
        num = gaussian_filter(lin[:, :, c] * mask_f, sigma=sigma, mode="nearest")
        out[:, :, c] = num / denom
    return out


def apply_optical_cascade(
    img_u8: np.ndarray,
    tear_sigma_x: float = 0.0,
    tear_sigma_y: float = 0.0,
    defocus_sigma: float = 0.0,
    straylight_s: float = 0.0,
    glare_sigma_frac: float = 0.08,
    amber_blue_gain: float = 1.0,
    amber_green_gain: float = 1.0,
    vignette_edge_gain: float = 1.0,
) -> np.ndarray:
    """Apply anterior-segment tear-film streak blur + spherical defocus + CIE cataract straylight
    + nuclear lens chromatic attenuation + small-pupil vignetting in relative linear-RGB space
    inside the detected circular retinal FOV.

    Note: for a 512x512 fundus image (~45 deg FOV), 1 pixel ~ 5.3 arcmin (~26 um on retina).
    """
    H, W, _ = img_u8.shape
    raw_mask = (img_u8.max(axis=2) > 10).astype(np.float32)
    lin = srgb_to_linear(img_u8)

    # 1. Optical PSF cascade: anisotropic tear-film streak blur + spherical defocus blur
    sx = float(np.hypot(tear_sigma_x, defocus_sigma))
    sy = float(np.hypot(tear_sigma_y, defocus_sigma))
    if sx > 0.05 or sy > 0.05:
        # scipy gaussian_filter sigma order is (row=y, col=x)
        lin = _masked_gaussian(lin, raw_mask, sigma=(sy, sx))

    # 2. Age-related nuclear sclerosis chromatic absorption (short-wavelength lens yellowing)
    if amber_blue_gain < 0.999 or amber_green_gain < 0.999:
        lin[:, :, 2] *= amber_blue_gain
        lin[:, :, 1] *= amber_green_gain

    # 3. CIE intraocular cataract straylight veiling: (1 - s)*I_opt + s*(I_opt * PSF_glare)
    if straylight_s > 0.0:
        g_sig = max(4.0, glare_sigma_frac * min(H, W))
        veiling = _masked_gaussian(lin, raw_mask, sigma=(g_sig, g_sig))
        lin = (1.0 - straylight_s) * lin + straylight_s * veiling

    # 4. Small-pupil senile miosis peripheral vignetting (radial cosine-like illumination roll-off)
    if vignette_edge_gain < 0.999:
        yy, xx = np.ogrid[:H, :W]
        cy, cx = (H - 1) / 2.0, (W - 1) / 2.0
        r2 = ((yy - cy) / (H / 2.0)) ** 2 + ((xx - cx) / (W / 2.0)) ** 2
        r2 = np.clip(r2, 0.0, 1.0)
        gain = (1.0 - (1.0 - vignette_edge_gain) * r2).astype(np.float32)
        lin = lin * gain[:, :, None]

    # Re-apply clean circular FOV border mask
    lin = lin * raw_mask[:, :, None]
    return linear_to_srgb_u8(lin)


def linear_straylight_compensate(
    img_u8: np.ndarray,
    s_est: float = 0.25,
    glare_sigma_frac: float = 0.10,
    unsharp_alpha: float = 0.45,
    unsharp_sigma: float = 1.6,
    *,
    enable_straylight_inv: bool = True,
    enable_unsharp: bool = True,
    enable_blue_gain: bool = True,
    return_stats: bool = False,
) -> np.ndarray | tuple[np.ndarray, dict[str, float | bool | int]]:
    """Configurable linear-light optical compensation pipeline with explicit I/U/B ablation switches.

    Operations (preserving exact legacy 111 order, mask construction, and uint8 output):
      I (enable_straylight_inv): approximate linear-light straylight veil inversion with
        wide-angle masked Gaussian veil estimate (sigma = max(4.0, glare_sigma_frac * min(H, W)))
        and denominator floor max(1 - s_est, 0.50).
      U (enable_unsharp): linear-light unsharp masking (alpha = unsharp_alpha, sigma = unsharp_sigma).
      B (enable_blue_gain): conditional blue-channel white-balance scaling when post-correction
        FOV mean ratio b_m / g_m < 0.30 (gain capped at 1.35, requiring >500 FOV pixels).
    """
    H, W, _ = img_u8.shape
    raw_mask = (img_u8.max(axis=2) > 10).astype(np.float32)
    lin = srgb_to_linear(img_u8)

    # I: Wide-angle masked Gaussian veil estimate & approximate linear-light straylight inversion
    if enable_straylight_inv and s_est > 0.0:
        g_sig = max(4.0, glare_sigma_frac * min(H, W))
        l_bg = _masked_gaussian(lin, raw_mask, sigma=(g_sig, g_sig))
        lin_rec = (lin - s_est * l_bg) / max(1.0 - s_est, 0.50)
        lin_rec = np.clip(lin_rec, 0.0, 1.0)
    else:
        lin_rec = lin.copy()

    # U: Linear-light optical unsharp masking for high-frequency MTF roll-off
    if enable_unsharp and unsharp_alpha > 0.0:
        blur = _masked_gaussian(lin_rec, raw_mask, sigma=(unsharp_sigma, unsharp_sigma))
        lin_rec = np.clip(lin_rec + unsharp_alpha * (lin_rec - blur), 0.0, 1.0)

    # B: Conditional blue-channel amplification when short-wavelength lens attenuation depletes b_m / g_m
    blue_activated = False
    blue_capped = False
    blue_scale = 1.0
    bg_ratio_pre = float("nan")
    m_bool = raw_mask > 0.5
    fov_px = int(m_bool.sum())
    if fov_px > 500:
        g_m = float(lin_rec[:, :, 1][m_bool].mean()) + 1e-5
        b_m = float(lin_rec[:, :, 2][m_bool].mean()) + 1e-5
        bg_ratio_pre = b_m / g_m
        if enable_blue_gain and bg_ratio_pre < 0.30:
            blue_activated = True
            raw_scale = 0.30 / bg_ratio_pre
            blue_capped = raw_scale >= 1.35
            blue_scale = min(1.35, raw_scale)
            lin_rec[:, :, 2] = np.clip(lin_rec[:, :, 2] * blue_scale, 0.0, 1.0)

    lin_rec = lin_rec * raw_mask[:, :, None]
    out_u8 = linear_to_srgb_u8(lin_rec)
    if return_stats:
        px_changed_vs_in = int(np.any(out_u8 != img_u8, axis=2).sum())
        return out_u8, {
            "fov_px": fov_px,
            "bg_ratio_pre": bg_ratio_pre,
            "blue_activated": blue_activated,
            "blue_capped": blue_capped,
            "blue_scale": float(blue_scale),
            "px_changed_vs_input": px_changed_vs_in,
        }
    return out_u8


def compute_riqs_features(img_u8: np.ndarray) -> dict[str, float]:
    """Open, deterministic Retinal Image Quality Score (RIQS) metrics inside eroded circular FOV.

    Exact implemented formulas on the green channel g = G / 255 inside the 10-iteration eroded
    FOV mask (gray = max(R, G, B) > 10; returns zeros if eroded FOV < 500 pixels):
      1. Sharpness S = percentile_90(hypot(Sobel_x(g), Sobel_y(g))) over eroded FOV pixels.
      2. Contrast  C = (p95(g) - p05(g)) / max(p95(g) + p05(g), 1e-4) (percentile Michelson-like).
      3. Exposure  E = clip(1 - |p50(g) - 0.38| / 0.38, 0, 1).
      4. Composite RIQS = 0.45 * min(S / 0.12, 1.5) + 0.40 * min(C / 0.45, 1.5) + 0.15 * E.
    Each feature is rounded to 5 decimal places.
    """
    mask = fundus_fov_mask(img_u8, erode_px=10)
    if mask.sum() < 500:
        return {"sharpness": 0.0, "contrast": 0.0, "exposure": 0.0, "riqs": 0.0}

    # Green channel carries highest retinal vasculature and hemorrhage absorption contrast
    g = img_u8[:, :, 1].astype(np.float32) / 255.0
    gx = sobel(g, axis=1)
    gy = sobel(g, axis=0)
    grad_mag = np.hypot(gx, gy)
    vals = g[mask]
    gvals = grad_mag[mask]

    # Top-10% gradient magnitude captures major vascular arcade sharpness (low/mid spatial freq)
    vessel_sharpness = float(np.percentile(gvals, 90))
    # Global Michelson-like green dynamic contrast (p95 - p05) / (p95 + p05)
    p05, p50, p95 = np.percentile(vals, [5, 50, 95])
    contrast = float((p95 - p05) / max(p95 + p05, 1e-4))
    # Exposure adequacy: penalize dark (<0.12) or saturated (>0.85) fundus medians
    exposure = float(np.clip(1.0 - abs(p50 - 0.38) / 0.38, 0.0, 1.0))

    # Composite monotonic quality score (higher = sharper, higher contrast, better exposed)
    riqs = float(0.45 * min(vessel_sharpness / 0.12, 1.5) + 0.40 * min(contrast / 0.45, 1.5) + 0.15 * exposure)
    return {
        "sharpness": round(vessel_sharpness, 5),
        "contrast": round(contrast, 5),
        "exposure": round(exposure, 5),
        "riqs": round(riqs, 5),
    }


CLINICAL_CONDITIONS = {
    "clean": dict(),
    "tear_prebreakup_p11": dict(tear_sigma_x=2.6, tear_sigma_y=0.5),
    "cataract_early_s15": dict(straylight_s=0.15, glare_sigma_frac=0.08, amber_blue_gain=0.88, amber_green_gain=0.96),
    "cataract_mod_s30": dict(straylight_s=0.30, glare_sigma_frac=0.10, amber_blue_gain=0.76, amber_green_gain=0.90),
    "miosis_defocus_1d": dict(defocus_sigma=1.8, vignette_edge_gain=0.55),
    "elderly_mild_combo": dict(
        tear_sigma_x=1.4, tear_sigma_y=0.4, defocus_sigma=1.0,
        straylight_s=0.15, glare_sigma_frac=0.08, amber_blue_gain=0.88, amber_green_gain=0.96,
        vignette_edge_gain=0.70,
    ),
    "elderly_mid_combo": dict(
        tear_sigma_x=1.9, tear_sigma_y=0.45, defocus_sigma=1.2,
        straylight_s=0.215, glare_sigma_frac=0.09, amber_blue_gain=0.83, amber_green_gain=0.94,
        vignette_edge_gain=0.64,
    ),
    "elderly_mod_combo": dict(
        tear_sigma_x=2.4, tear_sigma_y=0.5, defocus_sigma=1.4,
        straylight_s=0.28, glare_sigma_frac=0.10, amber_blue_gain=0.78, amber_green_gain=0.92,
        vignette_edge_gain=0.58,
    ),
    "mitigation_tears_only": dict(
        # Artificial tear instillation restores tear film (tear_sigma = 0), keeping mod cataract + miosis/defocus
        tear_sigma_x=0.0, tear_sigma_y=0.0, defocus_sigma=1.4,
        straylight_s=0.28, glare_sigma_frac=0.10, amber_blue_gain=0.78, amber_green_gain=0.92,
        vignette_edge_gain=0.58,
    ),
}
