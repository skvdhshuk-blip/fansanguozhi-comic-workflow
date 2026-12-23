#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成《反三国志》各卷卷首封面（00-卷首/封面.png，1088×1536），版式沿用《江山坤舆复》vol4/make_cover.py。

版式：纸纹底 + 右侧竖排大字卷名（墨字红描边）+ 左侧竖排「反三国志 · 第X卷」+
红色竖线 + 左下巨型卷号水印 + 底部红线与英文卷名。
用法：/usr/bin/python3 make_cover.py --vol 1
"""
import argparse
import importlib.util
import pathlib
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402

TITLE_MOD = pathlib.Path(__file__).resolve().parents[1] / 'skills' / 'yemo-comic-generator' / 'scripts' / 'make_title.py'
CJK = '/System/Library/Fonts/Supplemental/Songti.ttc'
W, H = 1088, 1536

CN_NUM = '一二三四'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vol', type=int, default=1)
    a = ap.parse_args()
    vol_no = a.vol
    vol_title = common.VOL_TITLE[vol_no]
    out = common.VOL / common.VOL_DIRS[vol_no] / '00-卷首' / '封面.png'
    out.parent.mkdir(parents=True, exist_ok=True)

    spec = importlib.util.spec_from_file_location('yemo_make_title', str(TITLE_MOD))
    mt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mt)

    ink = mt.hex2rgb('#16171B')
    accent = mt.hex2rgb('#B33A2B')
    paper = mt.hex2rgb('#F4EFE4')
    latin = mt.pick(mt.LATIN['serif']) or CJK
    typ = mt.Type(CJK, latin, 'serif')
    M = int(W * 0.089)  # 96

    img = mt.make_paper(W, H, paper).convert('RGBA')
    d = ImageDraw.Draw(img)

    # 右侧竖排大字（卷名，四字）
    size = mt.fit_v(vol_title, typ, int(W * 0.24), H - 380)
    col_x = W - M - size * 0.62
    y0 = int(H * 0.10)
    stroke = max(2, size // 26)
    y_end = typ.vertical(img, col_x, y0, vol_title, size, ink, stroke)
    d = ImageDraw.Draw(img)

    # 红色竖线
    rule_x = col_x - size * 1.45
    d.rectangle([rule_x, y0 + size * 0.10, rule_x + 5, y_end - size * 0.42], fill=accent)

    # 左侧竖排：反三国志 · 第X卷
    cx = 330
    cs = 72
    for i, ch in enumerate(common.BOOK):
        typ.draw(d, (cx, 222 + i * 102.8), ch, cs, ink, 0, 'c')
    typ.draw(d, (cx, 759), '·', 56, ink, 0, 'c')
    vol_label = f'第{CN_NUM[vol_no - 1]}卷'
    for i, ch in enumerate(vol_label):
        typ.draw(d, (cx, 887 + i * 102.8), ch, cs, ink, 0, 'c')

    # 左下巨型卷号水印
    gf = typ.latin(int(H * 0.30))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((M - 10, H - 240), f'{vol_no:02d}', font=gf, fill=accent + (30,), anchor='ls')
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)

    # 底部红线 + 英文卷名
    en = f'VOLUME {common.VOL_ROMAN[vol_no]} · {common.VOL_EN[vol_no]}'
    es = int(min(W, H) * 0.026)
    fe = typ.latin(es)
    ew = d.textlength(en, font=fe)
    if ew > W - M * 2:
        es = int(es * (W - M * 2) / ew)
        fe = typ.latin(es)
        ew = d.textlength(en, font=fe)
    d.text((M, H - 96), en, font=fe, fill=ink, anchor='lm')
    d.line([(M, H - 96 - es * 1.7), (M + min(ew, W - M * 2), H - 96 - es * 1.7)], fill=accent, width=3)

    img.convert('RGB').save(out)
    print('✓', out)


if __name__ == '__main__':
    main()
