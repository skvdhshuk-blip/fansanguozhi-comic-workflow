#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把《反三国志》各卷合成 A4 竖版 PDF（JPEG 重编码）。
用法：python3 pipeline/make_pdf.py --vol 1 --out "反三国志-第一卷-龙起荆襄.pdf" --quality 84
"""
import argparse
import io
import pathlib
import sys
import time
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402


def collect_pages(nums, vol_dir, include_cover=True):
    pages = []
    front = vol_dir / '00-卷首'
    if include_cover:
        p = front / '封面.png'
        if p.exists():
            pages.append(('cover', p))
        for p in sorted(front.glob('目录-*.png')):
            pages.append(('toc', p))
    for no in nums:
        c = common.CAT_BY_NO[no]
        ch = vol_dir / c['folder']
        t = ch / '页-00-扉页' / '扉页.png'
        if t.exists():
            pages.append(('title', t))
        for i in range(1, common.STORY_PAGES + 1):
            for sub in ('页-%02d' % i, '页-%d' % i):
                f = ch / sub / '成品页.png'
                if f.exists():
                    pages.append(('page', f))
                    break
    return pages


def jpeg_bytes(path, quality):
    im = Image.open(path).convert('RGB')
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=quality, optimize=True, subsampling=1)
    return buf.getvalue(), im.size


def build_pdf(pages, out_path, quality, title):
    PW, PH = 595.0, 842.0
    objs = [None]

    def add(data):
        objs.append(data)
        return len(objs) - 1

    catalog_id = add(None)
    pages_id = add(None)
    page_ids = []
    total = 0
    for kind, img_path in pages:
        data, (iw, ih) = jpeg_bytes(img_path, quality)
        total += len(data)
        img_id = add((f'<< /Type /XObject /Subtype /Image /Width {iw} /Height {ih} /ColorSpace /DeviceRGB '
                      f'/BitsPerComponent 8 /Filter /DCTDecode /Length {len(data)} >>\nstream\n').encode() + data + b'\nendstream')
        scale = min(PW / iw, PH / ih)
        dw, dh = iw * scale, ih * scale
        ox, oy = (PW - dw) / 2, (PH - dh) / 2
        content = f'q {dw:.3f} 0 0 {dh:.3f} {ox:.3f} {oy:.3f} cm /Im0 Do Q\n'.encode()
        content_id = add(f'<< /Length {len(content)} >>\nstream\n'.encode() + content + b'endstream')
        page_id = add((f'<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {PW} {PH}] '
                       f'/Resources << /XObject << /Im0 {img_id} 0 R >> >> /Contents {content_id} 0 R >>').encode())
        page_ids.append(page_id)
    kids = ' '.join(f'{p} 0 R' for p in page_ids)
    objs[pages_id] = f'<< /Type /Pages /Count {len(page_ids)} /Kids [{kids}] >>'.encode()
    objs[catalog_id] = f'<< /Type /Catalog /Pages {pages_id} 0 R >>'.encode()
    out = io.BytesIO()
    out.write(b'%PDF-1.5\n%\xe2\xe3\xcf\xd3\n')
    title_hex = 'FEFF' + title.encode('utf-16-be').hex().upper()
    info_id = add(f'<< /Title <{title_hex}> /Author (WH) /Producer (fx3-make-pdf) '
                  f'/CreationDate (D:{time.strftime("%Y%m%d%H%M%S")}) >>'.encode())
    offsets = [0] * len(objs)
    for i in range(1, len(objs)):
        offsets[i] = out.tell()
        out.write(f'{i} 0 obj\n'.encode())
        out.write(objs[i])
        out.write(b'\nendobj\n')
    xref = out.tell()
    out.write(f'xref\n0 {len(objs)}\n'.encode())
    out.write(b'0000000000 65535 f \n')
    for i in range(1, len(objs)):
        out.write(f'{offsets[i]:010d} 00000 n \n'.encode())
    out.write(f'trailer\n<< /Size {len(objs)} /Root {catalog_id} 0 R /Info {info_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    pathlib.Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(out_path).write_bytes(out.getvalue())
    return len(page_ids), total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vol', type=int, default=1)
    ap.add_argument('--out', required=True)
    ap.add_argument('--quality', type=int, default=84)
    ap.add_argument('--chapters', default='')
    ap.add_argument('--no-cover', action='store_true')
    a = ap.parse_args()
    rows = [c for c in common.CATALOG if c['vol'] == a.vol]
    vol_dir = common.VOL / rows[0]['vol_folder']
    if a.chapters:
        nums = []
        for part in a.chapters.split(','):
            if '-' in part:
                x, y = part.split('-')
                nums.extend(range(int(x), int(y) + 1))
            else:
                nums.append(int(part))
    else:
        nums = [c['no'] for c in rows]
    pages = collect_pages(nums, vol_dir, include_cover=not a.no_cover)
    title = f"反三国志 第{'一二三四'[a.vol - 1]}卷 {common.VOL_TITLE[a.vol]}"
    n, total = build_pdf(pages, a.out, a.quality, title)
    print(f'✓ PDF {a.out}: {n} 页, JPEG 合计 {total/1e6:.1f} MB, q={a.quality}')


if __name__ == '__main__':
    main()
