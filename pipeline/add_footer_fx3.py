#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给《反三国志》成品漫画页加一条书刊式页脚（纸色条 + 书名 + 回目 + 卷名）。

与《江山坤舆复》`漫画/_工具/add_footer.py` 同款版式：
  - 页脚条追加在图片底部（不改动画面），宽度与页面一致，高度默认 46px；
  - 纸色底（244,239,228）、顶部 2px 细红线分隔、宋体墨字（58,51,42）；
  - 左侧：《反三国志》· <chapter>；右侧：<right>（如：第一卷 · 龙起荆襄）；
  - 只为「文字模式 C · 成品页」加；无字页不要加。

用法：
  /usr/bin/python3 add_footer_fx3.py --in 成品页.png --out 成品页.png --chapter "第一回 省诈书水镜留元直" --right "第一卷 · 龙起荆襄"
"""
import argparse
import pathlib
from PIL import Image, ImageDraw, ImageFont

SONGTI = "/System/Library/Fonts/Supplemental/Songti.ttc"
PAPER = (244, 239, 228)
INK = (58, 51, 42)
ACCENT = (142, 47, 36)
BAR = 46


def load_font(size, bold=False):
    try:
        return ImageFont.truetype(SONGTI, size, index=0 if bold else 6)
    except Exception:
        return ImageFont.load_default()


def add_footer(page_path, out_path, chapter="", right="", bar=BAR, book="反三国志"):
    src = Image.open(page_path).convert("RGB")
    W, H = src.size
    canvas = Image.new("RGB", (W, H + bar), PAPER)
    canvas.paste(src, (0, 0))
    d = ImageDraw.Draw(canvas)
    # 顶部一条细红线作为分隔
    d.line([(0, H), (W, H)], fill=ACCENT, width=2)
    margin = max(20, int(W * 0.026))
    fs = max(14, int(bar * 0.42))
    f = load_font(fs)
    fb = load_font(fs, bold=True)
    left = f"《{book}》"
    mid = f" · {chapter}" if chapter else ""
    tw = d.textlength(left, font=fb)
    d.text((margin, H + bar / 2), left, font=fb, fill=INK, anchor="lm")
    if mid:
        d.text((margin + tw, H + bar / 2), mid, font=f, fill=INK, anchor="lm")
    if right:
        d.text((W - margin, H + bar / 2), right, font=f, fill=INK, anchor="rm")
    out = pathlib.Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description="成品漫画页加页脚（新国风书刊式）")
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--book", default="反三国志")
    ap.add_argument("--chapter", default="")
    ap.add_argument("--right", default="")
    ap.add_argument("--bar", type=int, default=BAR)
    a = ap.parse_args()
    add_footer(a.inp, a.out, a.chapter, a.right, a.bar, a.book)


if __name__ == "__main__":
    main()
