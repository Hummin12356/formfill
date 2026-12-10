"""通用中文表格自动填写：矢量线 → 标签单元格 → 右侧填写位 → 填值

原理：
1. 用文字层找出所有「标签词」（中国人写的表，标签总在填写位左边）；
2. 标签单元格由矢量线围成；填入位就是标签右边、同一行、紧邻到第一条竖线之间的那块；
3. 那块里若已有字，说明右边不是填写位，跳过；
4. 值按框宽自动缩字号、居中，打印体用宋体，签名与日期用手写体。
"""
import os
import re

import numpy as np
import pymupdf

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(BASE, "fonts")
PRINT = os.environ.get("FORMFILL_PRINT_FONT") or "/usr/share/fonts/truetype/arphic/uming.ttc"
HAND = os.path.join(FONTS, "MaShanZheng-Regular.ttf")
TOL = 2.0


def lines(page):
    hs, vs = [], []

    def add_rect(r):
        if r.height < 3.0 and r.width > 5:
            hs.append((r.x0, r.x1, (r.y0 + r.y1) / 2))
        elif r.width < 3.0 and r.height > 5:
            vs.append((r.y0, r.y1, (r.x0 + r.x1) / 2))
        else:
            hs.extend([(r.x0, r.x1, r.y0), (r.x0, r.x1, r.y1)])
            vs.extend([(r.y0, r.y1, r.x0), (r.y0, r.y1, r.x1)])

    for d in page.get_drawings():
        for it in d["items"]:
            if it[0] == "l":
                p1, p2 = it[1], it[2]
                if abs(p1.y - p2.y) < 1.5 and abs(p1.x - p2.x) > 5:
                    hs.append((min(p1.x, p2.x), max(p1.x, p2.x), (p1.y + p2.y) / 2))
                elif abs(p1.x - p2.x) < 1.5 and abs(p1.y - p2.y) > 5:
                    vs.append((min(p1.y, p2.y), max(p1.y, p2.y), (p1.x + p2.x) / 2))
            elif it[0] == "re":
                add_rect(it[1])
        if d["type"] == "f":
            add_rect(d["rect"])
    return hs, vs


def uniq(vals, tol=TOL):
    out = []
    for v in sorted(vals):
        if out and abs(v - out[-1]) <= tol:
            out[-1] = (out[-1] + v) / 2
        else:
            out.append(v)
    return out


def _need_font(path):
    if not os.path.exists(path):
        raise SystemExit(
            "缺手写体：%s\n先跑一次 python tools/get_font.py 下载（OFL 授权，随用随下）" % path)


def insert_fit(page, rect, text, font_path, base_fs, hand=False, pad=3.0, align=1):
    _need_font(font_path)
    f = pymupdf.Font(fontfile=font_path)
    pad = 2.0
    fs = min(base_fs, rect.height * 0.60)
    while fs > 4.2 and f.text_length(text, fontsize=fs) > rect.width - 6:
        fs -= 0.2
    tw = f.text_length(text, fontsize=fs)
    x = rect.x0 + max(pad, (rect.width - tw) / 2)
    y = rect.y0 + rect.height / 2 + fs * 0.36
    page.insert_text(pymupdf.Point(x, y), text, fontsize=fs, fontfile=font_path,
                     fontname="Hand" if hand else "Print", overlay=True,
                     color=(0.10, 0.13, 0.45) if hand else (0.05, 0.05, 0.05))


def label_cells(page):
    """把文字按行聚成标签块，返回 [(text, rect)]，只看宽度小于 170pt 的标签"""
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            txt = "".join(s["text"] for s in l["spans"]).strip()
            if not txt:
                continue
            r = pymupdf.Rect(l["bbox"])
            if r.width < 170 and r.height < 40:
                out.append((txt, r))
    return out


DPI = 200
PX = DPI / 72.0


def dark_mask(page):
    pix = page.get_pixmap(dpi=DPI)
    arr = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
    gray = arr[..., :3].mean(axis=2)
    return gray < 170


def find_vert(mask, x_start, y0, y1, step=1, ratio=0.6):
    """从 x_start 向 step 方向找第一条竖线（该行带内足够黑）"""
    h, w = mask.shape
    y0, y1 = max(0, int(y0)), min(h, int(y1))
    if y1 - y0 < 3:
        y1 = min(h, y0 + 3)
    x = int(x_start)
    while 0 <= x < w:
        col = mask[y0:y1, x]
        if col.mean() >= ratio:
            return x
        x += step
        if step > 0 and x > w - 2:
            break
    return None


def find_horz(mask, x0, x1, y_start, step=1, ratio=0.6):
    h, w = mask.shape
    x0, x1 = max(0, int(x0)), min(w, int(x1))
    y = int(y_start)
    while 0 <= y < h:
        row = mask[y, x0:x1]
        if row.mean() >= ratio:
            return y
        y += step
        if step > 0 and y > h - 2:
            break
    return None


def build_targets(page):
    """像素找框：标签右侧第一条竖线到第二条竖线之间，就是填写位"""
    mask = dark_mask(page)
    targets = []
    for txt, r in label_cells(page):
        y0, y1 = r.y0 * PX + 2, r.y1 * PX - 2
        left = find_vert(mask, r.x0 * PX - 2, y0, y1, step=-1)
        right1 = find_vert(mask, r.x1 * PX + 1, y0, y1)
        if right1 is None:
            cand = pymupdf.Rect(r.x1 + 2, r.y0, min(page.rect.width - 12, r.x1 + 380), r.y1)
            if cand.width > 60 and not page.get_text("text", clip=cand).strip():
                targets.append((txt, r, cand))
            continue
        right2 = find_vert(mask, right1 + 3, y0, y1)
        open_end = right2 is None
        if open_end:
            right2 = mask.shape[1] - 1
        if open_end:
            x0, x1 = r.x1 / 1.0 + 2, right1 / PX - 2
        else:
            x0, x1 = right1 / PX, right2 / PX
        if x1 - x0 < 28:
            continue
        top = find_horz(mask, right1 + 2, right2 - 2, y0, step=-1)
        bottom = find_horz(mask, right1 + 2, right2 - 2, y1, step=1)
        top_pt = (top if top is not None else r.y0 * PX) / PX
        bot_pt = (bottom if bottom is not None else r.y1 * PX) / PX
        if bot_pt - top_pt < 8:
            top_pt, bot_pt = r.y0, r.y1
        tgt = pymupdf.Rect(x0, top_pt, x1, bot_pt)
        if not open_end and (tgt.x1 > page.rect.width - 4 or tgt.width > page.rect.width * 0.88):
            continue
        if open_end and tgt.x1 > page.rect.width - 2:
            tgt.x1 = page.rect.width - 8
        if page.get_text("text", clip=tgt).strip():
            continue
        targets.append((txt, r, tgt))
    return targets, mask


def box_before(page, label_rect):
    """找标签左侧最近的 □ 字形，返回它的精确外框"""
    best = None
    for b in page.get_text("rawdict")["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            for sp in l["spans"]:
                for ch in sp["chars"]:
                    if ch["c"] not in ("□", "☐", "口", "○", "◯", "〇"):
                        continue
                    r = pymupdf.Rect(ch["bbox"])
                    gap = label_rect.x0 - r.x0
                    if 0 < gap < 26 and abs((r.y0 + r.y1) / 2 - (label_rect.y0 + label_rect.y1) / 2) < 8:
                        if best is None or r.x0 > best.x0:
                            best = r
    return best


def tick(page, label, size=None):
    """在标签前的方框里打勾，勾画在框内"""
    hits = page.search_for(label)
    if not hits:
        return False
    r = hits[0]
    box = box_before(page, r)
    if box is None:
        return False
    if page.get_text("text", clip=box).strip() in ("○", "◯", "〇"):
        c = pymupdf.Point((box.x0 + box.x1) / 2, (box.y0 + box.y1) / 2)
        page.draw_circle(c, box.height * 0.34, color=(0.08, 0.10, 0.35),
                         fill=(0.08, 0.10, 0.35), width=0.6)
        return True
    pad = box.height * 0.16
    x0, y0, x1, y1 = box.x0 + pad, box.y0 + pad, box.x1 - pad, box.y1 - pad
    w, h = x1 - x0, y1 - y0
    col = (0.08, 0.10, 0.35)
    lw = max(0.9, box.height * 0.09)
    page.draw_line((x0 + 0.04 * w, y0 + 0.50 * h), (x0 + 0.36 * w, y0 + 0.92 * h), color=col, width=lw)
    page.draw_line((x0 + 0.36 * w, y0 + 0.92 * h), (x0 + 0.99 * w, y0 - 0.02 * h), color=col, width=lw)
    return True


def sign(page, label, value, width=64):
    """在“签字”后手写名字"""
    hits = page.search_for(label)
    if not hits:
        return False
    r = hits[0]
    spot = pymupdf.Rect(r.x1 + 4, r.y0 - 2, r.x1 + 4 + width, r.y1 + 2)
    insert_fit(page, spot, value, HAND, 15.0, True)
    return True


def fill(pdf_path, values, out_path=None, base_fs=12.0, ticks=(), signs=(), dump=False):
    doc = pymupdf.open(pdf_path)
    page = doc[0]
    targets, _ = build_targets(page)
    filled, seen = [], []
    used = {}
    for txt, lr, tgt in targets:
        flat = re.sub(r"\s+", "", txt)
        for key, val in values.items():
            key = re.sub(r"\s+", "", key)
            n = used.get(key, 0)
            seq = val if isinstance(val, (list, tuple)) else [val]
            if key in flat and n < len(seq):
                if any(abs(tgt.y0 - s[0]) < 4 and abs(tgt.x0 - s[1]) < 4 for s in seen):
                    continue
                used[key] = n + 1
                val = seq[n]
                seen.append((tgt.y0, tgt.x0))
                hand = key in ("日期", "填表日期", "签名", "申请人签名") or "签字" in key
                insert_fit(page, tgt, val, HAND if hand else PRINT, base_fs, hand)
                filled.append((txt, key, val, tuple(round(v, 1) for v in tgt)))
                break
    for key in ("填表日期", "填表时间", "日期"):
        if key not in used and key in values:
            hits = page.search_for(key + "：") or page.search_for(key)
            if hits:
                r = hits[0]
                limit = page.rect.width - 12
                for nx in ("年", "月", "日"):
                    for h in page.search_for(nx):
                        if abs(h.y0 - r.y0) < 12 and h.x0 > r.x1 + 10:
                            limit = min(limit, h.x0 - 6)
                            break
                spot = pymupdf.Rect(r.x1 + 4, r.y0 - 1,
                                    max(r.x1 + 40, min(r.x1 + 4 + 118, limit)), r.y1 + 1)
                insert_fit(page, spot, values[key], HAND, 15.0, True)
                filled.append((key + "（右侧空位）", key, values[key],
                               tuple(round(v, 1) for v in spot)))
    for lab in ticks:
        tick(page, lab)
    nm = values.get("姓名", "王小明")
    if isinstance(nm, (list, tuple)):
        nm = nm[0]
    for lab in signs:
        who = nm
        if isinstance(lab, (list, tuple)):
            lab, who = lab
        sign(page, lab, who)
    if out_path is None:
        out_path = re.sub(r"\.pdf$", "_已填.pdf", pdf_path)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    dst = out_path
    try:
        doc.subset_fonts(verbose=False)
    except Exception:
        pass
    doc.save(dst, garbage=4, deflate=True)
    return (filled, dst, len(ticks)) if not dump else (filled, targets)
