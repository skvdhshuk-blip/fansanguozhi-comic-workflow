#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""扫描《反三国志》成品页中「气泡表之外的大块纯白区域」，识别模型自绘的空白气泡。

用法：
  /usr/bin/python3 scan_bubbles.py --vol 1
  /usr/bin/python3 scan_bubbles.py --vol 1 --montage /tmp/x.jpg
"""
import argparse
import json
import pathlib
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402

SC = 4


def white_components(path):
    im = Image.open(path).convert('RGB')
    sw, sh = im.size[0] // SC, im.size[1] // SC
    a = np.asarray(im.resize((sw, sh), Image.BILINEAR))
    mask = (a[:, :, 0] > 232) & (a[:, :, 1] > 232) & (a[:, :, 2] > 228)
    seen = np.zeros_like(mask, dtype=bool)
    comps = []
    for y in range(sh):
        for x in np.where(mask[y] & ~seen[y])[0]:
            if seen[y, x]:
                continue
            q = deque([(y, x)])
            seen[y, x] = True
            area = 0
            x0 = x1 = x
            y0 = y1 = y
            while q:
                cy, cx = q.popleft()
                area += 1
                if cx < x0:
                    x0 = cx
                if cx > x1:
                    x1 = cx
                if cy < y0:
                    y0 = cy
                if cy > y1:
                    y1 = cy
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < sh and 0 <= nx < sw and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        q.append((ny, nx))
            comps.append((area * SC * SC, x0 * SC, y0 * SC, (x1 + 1) * SC, (y1 + 1) * SC))
    return comps


def overlaps(box, boxes, margin=18):
    x0, y0, x1, y1 = box
    for bx, by, bw, bh in boxes:
        if x0 < bx + bw + margin and x1 > bx - margin and y0 < by + bh + margin and y1 > by - margin:
            return True
    return False


def looks_like_bubble(area, w, h):
    if area < 2600:
        return False
    if w > 620 or h < 36:
        return False
    if w < 50 and h < 50:
        return False
    return True


def scan(vol_no, include_montage=None):
    rows = [c for c in common.CATALOG if c['vol'] == vol_no]
    vol_dir = common.VOL / rows[0]['vol_folder']
    flagged = []
    for c in rows:
        ch = vol_dir / c['folder']
        if not ch.is_dir():
            continue
        for pd in sorted(ch.glob('页-*')):
            if '扉页' in pd.name:
                continue
            fin, rep = pd / '成品页.png', pd / '成品页.report.json'
            if not fin.exists() or not rep.exists():
                continue
            r = json.load(open(rep, encoding='utf-8'))
            known = [b['box'] for b in r.get('bubbles', [])]
            extra = []
            for area, x, y, x1, y1 in white_components(fin):
                if overlaps((x, y, x1, y1), known):
                    continue
                if looks_like_bubble(area, x1 - x, y1 - y):
                    extra.append((area, x, y, x1 - x, y1 - y))
            if extra:
                extra.sort(reverse=True)
                flagged.append((c['folder'], pd.name, fin, extra))
    for ch, pg, fin, extra in flagged:
        print(f"{ch} {pg}: " + ", ".join(f"{w}x{h}@({x},{y}) area={a}" for a, x, y, w, h in extra))
    print(f"TOTAL flagged pages: {len(flagged)}")
    if include_montage and flagged:
        cands = []
        for ch, pg, fin, extra in flagged:
            for a, x, y, w, h in extra[:3]:
                cands.append((ch, pg, fin, x, y, w, h))
        cell_w, cell_h, cols = 300, 300, 5
        rows_n = (len(cands) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * cell_w, rows_n * (cell_h + 22)), (30, 30, 30))
        d = ImageDraw.Draw(sheet)
        for i, (ch, pg, fin, x, y, w, h) in enumerate(cands):
            im = Image.open(fin).convert('RGB')
            pad = 40
            box = (max(0, x - pad), max(0, y - pad), min(im.width, x + w + pad), min(im.height, y + h + pad))
            crop = im.crop(box)
            crop.thumbnail((cell_w - 8, cell_h - 8))
            cx = (i % cols) * cell_w + (cell_w - crop.width) // 2
            cy = (i // cols) * (cell_h + 22) + 20
            sheet.paste(crop, (cx, cy))
            d.text(((i % cols) * cell_w + 4, (i // cols) * (cell_h + 22) + 4),
                   f"{ch[:6]} {pg} {x},{y}", fill=(255, 220, 120))
        sheet.save(include_montage, quality=88)
        print("montage:", include_montage, sheet.size)
    return flagged


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--vol', type=int, default=1)
    ap.add_argument('--montage', default='')
    a = ap.parse_args()
    scan(a.vol, a.montage or None)
