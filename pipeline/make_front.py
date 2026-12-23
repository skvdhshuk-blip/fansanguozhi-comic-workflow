#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《反三国志》各卷卷首目录页（00-卷首/目录-1.png，1088×1536）。

版式与《江山坤舆复》vol4/make_front.py 同款：纸纹纸色底、宋体「目 录」+ C O N T E N T S、
红色分隔线、第X回（朱红）+ 回目上下句 + 点线 + 页码，页脚「《反三国志》· 第X卷 卷名」。
页序：1 封面 / 2 目录（15 回一页）/ 3 起第一回扉页，每回 10 页（1 扉页 + 9 正文）。
用法：/usr/bin/python3 make_front.py --vol 1
"""
import argparse
import pathlib
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402

SONGTI = '/System/Library/Fonts/Supplemental/Songti.ttc'
HIRA = '/System/Library/Fonts/Hiragino Sans GB.ttc'
PAPER = (244, 239, 228)
INK = (58, 51, 42)
ACCENT = (142, 47, 36)
GREY = (120, 110, 96)
W, H = 1088, 1536


def f_song(size, bold=False):
    return ImageFont.truetype(SONGTI, size, index=0 if bold else 6)


def f_hira(size):
    return ImageFont.truetype(HIRA, size)


def dotted(draw, x0, x1, y, color, step=12, r=1):
    x = x0
    while x < x1:
        draw.ellipse([x, y - r, x + r * 2, y + r], fill=color)
        x += step


def make_toc(vol_no, entries):
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    # 右上角小字（与 vol4 一致：01 / 01）
    d.text((W - 96, 84), '01 / 01', font=f_hira(20), fill=(150, 140, 124), anchor='rt')
    d.text((96, 96), '目 录', font=f_song(92, bold=True), fill=INK)
    d.text((100, 214), 'C O N T E N T S', font=f_hira(24), fill=ACCENT)
    d.line([(96, 266), (W - 96, 266)], fill=ACCENT, width=3)
    d.line([(96, 274), (W - 96, 274)], fill=(210, 200, 182), width=1)
    top, row_h = 316, 58
    tx = 100 + d.textlength('第十五回', font=f_song(24, bold=True)) + 26
    for i, (c, page_no) in enumerate(entries):
        y = top + i * row_h
        label = f'第{c["cn"]}回'
        d.text((100, y), label, font=f_song(24, bold=True), fill=ACCENT, anchor='ls')
        title = f'{c["title"]}  {c["subtitle"]}'
        d.text((tx, y), title, font=f_song(27), fill=INK, anchor='ls')
        tw = d.textlength(title, font=f_song(27))
        pno = str(page_no)
        pw = d.textlength(pno, font=f_hira(24))
        d.text((W - 100, y), pno, font=f_hira(24), fill=INK, anchor='rs')
        x0 = tx + tw + 16
        x1 = W - 100 - pw - 16
        if x1 > x0 + 20:
            dotted(d, x0, x1, y - 8, (176, 164, 144))
    # 页脚
    d.line([(96, H - 96), (W - 96, H - 96)], fill=(210, 200, 182), width=1)
    d.text((96, H - 68), f'《{common.BOOK}》· 第{vol_no}卷 {common.VOL_TITLE[vol_no]} · {common.AUTHOR} 原著',
           font=f_song(20), fill=GREY, anchor='ls')
    d.text((W - 96, H - 68), f'全卷 {len(entries)} 回 · {len(entries) * (1 + common.STORY_PAGES) + 2} 页',
           font=f_hira(20), fill=GREY, anchor='rs')
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vol', type=int, default=1)
    a = ap.parse_args()
    vol_no = a.vol
    rows = [c for c in common.CATALOG if c['vol'] == vol_no]
    assert len(rows) == 15
    vol_dir = common.VOL / rows[0]['vol_folder']
    front = vol_dir / '00-卷首'
    front.mkdir(parents=True, exist_ok=True)
    entries = [(c, 3 + (c['no'] - rows[0]['no']) * (1 + common.STORY_PAGES)) for c in rows]
    out = front / '目录-1.png'
    make_toc(vol_no, entries).save(out)
    print('✓', out)


if __name__ == '__main__':
    main()
