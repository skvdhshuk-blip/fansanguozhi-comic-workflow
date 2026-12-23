#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重新生成指定页（修复「模型自绘空白气泡」等页级瑕疵）。

用法：/usr/bin/python3 regen_pages.py --pages 4-2,6-1,6-2 --seed-offset 1000 [--keep-prompt]
"""
import argparse
import json
import pathlib
import shutil
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402
import run_batch  # noqa: E402

STRENGTHEN = ("\n\nSTRICT: This is finished full-bleed artwork only. Paint no speech bubble, no white oval, no white "
              "box, no blank placeholder shape, no frame and no text anywhere on the page. All lettering is added later "
              "in post-production.")


def page_dir(no, i):
    c = common.CAT_BY_NO[no]
    ch = run_batch.chapter_dir(c)
    for sub in ('页-%02d' % i, '页-%d' % i):
        if (ch / sub).exists():
            return ch / sub, f"第{c['cn']}回 {c['title']}", run_batch.right_label(c)
    raise SystemExit(f'找不到 ch{no} P{i}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--pages', required=True, help='如 4-2,6-1,6-2')
    ap.add_argument('--seed-offset', type=int, default=1000)
    ap.add_argument('--no-strengthen', action='store_true')
    a = ap.parse_args()
    run_batch.ensure_service()
    for spec in a.pages.split(','):
        spec = spec.strip()
        if not spec:
            continue
        no, i = [int(x) for x in spec.split('-')]
        pdir, chapter_title, right = page_dir(no, i)
        seed = no * 100 + i + a.seed_offset
        bak = pdir / '旧版-重绘前'
        bak.mkdir(exist_ok=True)
        for name in ('无字页.png', '成品页.png', '无字页.meta.json', '成品页.report.json', 'prompt.txt'):
            src = pdir / name
            if src.exists() and not (bak / name).exists():
                shutil.copy2(src, bak / name)
        pt = pdir / 'prompt.txt'
        txt = pt.read_text(encoding='utf-8').rstrip()
        if not a.no_strengthen and 'STRICT: Paint no speech balloon' not in txt:
            pt.write_text(txt + STRENGTHEN + '\n', encoding='utf-8')
        for name in ('无字页.png', '成品页.png', '无字页.meta.json', '成品页.report.json'):
            f = pdir / name
            if f.exists():
                f.unlink()
        run_batch.log(f"regen ch{no:02d}_P{i:02d} seed={seed} ...")
        el = run_batch.gen_image(pdir, seed, len(pt.read_text(encoding='utf-8')))
        run_batch.log(f"regen ch{no:02d}_P{i:02d} done in {el}s")
        rep = run_batch.letter_page(pdir, chapter_title, right)
        ok = bool(rep and rep.get('ok'))
        warns = rep.get('warnings') if rep else None
        run_batch.log(f"regen ch{no:02d}_P{i:02d}: lettering={'ok' if ok else 'warn'} bubbles={len(rep['bubbles']) if rep else 0} warnings={warns}")


if __name__ == '__main__':
    main()
