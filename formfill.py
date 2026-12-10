#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""formfill：没有输入框的纸质表，也能填。

子命令：
    python formfill.py detect 表.pdf
    python formfill.py fill   表.pdf --data 数据.json --out 结果.pdf
    python formfill.py enhance 表.pdf --out 清晰版.pdf [--gray]
    python formfill.py demo   （生成五张示例表并填一遍）
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pymupdf
from core import engine, enhance as enh


def cmd_detect(args):
    doc = pymupdf.open(args.pdf)
    total = 0
    for i, page in enumerate(doc):
        targets, _ = engine.build_targets(page)
        total += len(targets)
        print(f"第 {i + 1} 页：{len(targets)} 个填写位")
        for txt, label_rect, rect in targets:
            print(f"  {txt[:16]:<18} x={rect.x0:.0f} y={rect.y0:.0f} "
                  f"w={rect.width:.0f} h={rect.height:.0f}")
    print(f"合计 {total} 个填写位")


def cmd_fill(args):
    data = json.load(open(args.data, encoding="utf-8"))
    values = data.get("values", data)
    signs = tuple(data.get("signs", ()))
    ticks = tuple(data.get("ticks", ()))
    out = args.out or os.path.splitext(args.pdf)[0] + "_已填.pdf"
    filled, dst, n_tick = engine.fill(args.pdf, values, out, ticks=ticks, signs=signs)
    print(f"填了 {len(filled)} 处，勾选 {n_tick} 个 -> {dst}")
    for label, key, val, rect in filled:
        print(f"  {label[:16]:<18} <- {val}")


def cmd_enhance(args):
    out = args.out or os.path.splitext(args.pdf)[0] + "_清晰版.pdf"
    st = enh.run(args.pdf, out, dpi=args.dpi, gamma=args.gamma, gray=args.gray)
    print(f"{st['pages']} 页，暗像素 {st['before']:.2%} -> {st['after']:.2%}")
    print(f"输出：{out}")


def cmd_demo(args):
    here = os.path.dirname(os.path.abspath(__file__))
    os.system(f"{sys.executable} {os.path.join(here, 'tools', 'make_templates.py')}")
    os.system(f"{sys.executable} {os.path.join(here, 'tools', 'fill_templates.py')}")


def main():
    ap = argparse.ArgumentParser(description="formfill：填没有输入框的纸质表")
    sub = ap.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("detect", help="识别填写位")
    d.add_argument("pdf")
    d.set_defaults(func=cmd_detect)

    f = sub.add_parser("fill", help="按数据填表")
    f.add_argument("pdf")
    f.add_argument("--data", required=True, help="JSON：values / ticks / signs")
    f.add_argument("--out")
    f.set_defaults(func=cmd_fill)

    e = sub.add_parser("enhance", help="扫描件增强：压底灰、加深笔画")
    e.add_argument("pdf")
    e.add_argument("--out")
    e.add_argument("--dpi", type=int, default=300)
    e.add_argument("--gamma", type=float, default=1.5)
    e.add_argument("--gray", action="store_true")
    e.set_defaults(func=cmd_enhance)

    dm = sub.add_parser("demo", help="生成示例表并填一遍")
    dm.set_defaults(func=cmd_demo)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
