# -*- coding: utf-8 -*-
"""扫描件先增强再填：压掉底灰、加深笔画，红章与红手印保持红色。

用法：
    python formfill.py enhance 表.pdf --out 清晰版.pdf            # 彩色保留（默认）
    python formfill.py enhance 表.pdf --out 清晰版.pdf --gray     # 纯灰度，文件更小
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pymupdf

DEFAULT_DPI = 300
GAMMA = 1.5
P_LO, P_HI = 1.0, 99.5
SHARPEN_AMOUNT = 0.3
SHARPEN_SIGMA = 1.0


def _blur(a, sigma):
    try:
        from scipy import ndimage
        return ndimage.gaussian_filter(a, sigma=sigma, mode="nearest")
    except Exception:
        k = max(1, int(sigma * 3)) * 2 + 1
        ker = np.ones(k) / k
        out = np.apply_along_axis(lambda m: np.convolve(m, ker, mode="same"), 0, a)
        return np.apply_along_axis(lambda m: np.convolve(m, ker, mode="same"), 1, out)


def enhance(channel, gamma=GAMMA):
    g = channel.astype(np.float64)
    lo, hi = np.percentile(g, [P_LO, P_HI])
    if hi - lo < 1.0:
        return np.clip(g, 0, 255).astype(np.uint8)
    g = np.clip((g - lo) / (hi - lo) * 255.0, 0, 255)
    g = 255.0 * np.power(g / 255.0, gamma)
    g = g + SHARPEN_AMOUNT * (g - _blur(g, SHARPEN_SIGMA))
    return np.clip(g, 0, 255).astype(np.uint8)


def _page(args):
    path, idx, dpi, gamma, gray, jpeg_q = args
    doc = pymupdf.open(path)
    try:
        pix = doc[idx].get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY if gray else pymupdf.csRGB)
    finally:
        doc.close()
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    dark_before = float((arr.mean(axis=2) < 128).mean())
    if gray:
        out = enhance(arr[..., 0], gamma)[:, :, None]
        cs = pymupdf.csGRAY
    else:
        out = np.stack([enhance(arr[..., c], gamma) for c in range(3)], axis=2)
        cs = pymupdf.csRGB
    dark_after = float((out.mean(axis=2) < 128).mean())
    h, w = out.shape[:2]
    pm = pymupdf.Pixmap(cs, w, h, out.tobytes(), False)
    data = pm.tobytes("jpeg", jpg_quality=jpeg_q) if jpeg_q else pm.tobytes("png")
    return data, dark_before, dark_after


def run(src, dst, dpi=DEFAULT_DPI, gamma=GAMMA, gray=False, jpeg_q=90, workers=None):
    src_doc = pymupdf.open(src)
    rects = [src_doc[i].rect for i in range(src_doc.page_count)]
    n = src_doc.page_count
    src_doc.close()
    out = pymupdf.open()
    before, after = [], []
    jobs = ((src, i, dpi, gamma, gray, jpeg_q) for i in range(n))
    with ProcessPoolExecutor(max_workers=workers or os.cpu_count()) as ex:
        for i, (data, b, a) in enumerate(ex.map(_page, jobs, chunksize=1)):
            page = out.new_page(width=rects[i].width, height=rects[i].height)
            page.insert_image(page.rect, stream=data)
            before.append(b)
            after.append(a)
    out.save(dst, garbage=4, deflate=True)
    out.close()
    return {"pages": n, "before": float(np.mean(before)), "after": float(np.mean(after))}


def _cli():
    ap = argparse.ArgumentParser(description="扫描件增强：压底灰、加深笔画，红色保留")
    ap.add_argument("-i", "--input", required=True)
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--dpi", type=int, default=DEFAULT_DPI)
    ap.add_argument("--gamma", type=float, default=GAMMA)
    ap.add_argument("--gray", action="store_true", help="输出灰度版，体积更小")
    ap.add_argument("--jpeg-quality", type=int, default=90)
    a = ap.parse_args()
    st = run(a.input, a.output, a.dpi, a.gamma, a.gray, a.jpeg_quality)
    print(f"{st['pages']} 页，暗像素 {st['before']:.2%} -> {st['after']:.2%}")
    print(f"输出：{os.path.abspath(a.output)} {os.path.getsize(a.output)/1024/1024:.1f} MB")


if __name__ == "__main__":
    _cli()
