#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为《反三国志》各回生成章节扉页（页-00-扉页/扉页.png，1088×1536）。

与《江山坤舆复》同款纸纹扉页：竖排大字回目 + 回次竖排 + 巨号回数水印 + 底部英文回名。
用法：/usr/bin/python3 make_titles.py --chapters 1-15
"""
import argparse
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402

TITLE_SCRIPT = pathlib.Path(__file__).resolve().parents[1] / 'skills' / 'yemo-comic-generator' / 'scripts' / 'make_title.py'
SONGTI = '/System/Library/Fonts/Supplemental/Songti.ttc'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapters', default='1-15')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    nums = []
    for part in a.chapters.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            x, y = part.split('-')
            nums.extend(range(int(x), int(y) + 1))
        else:
            nums.append(int(part))
    made = skipped = 0
    for no in nums:
        c = common.CAT_BY_NO[no]
        out_dir = common.VOL / c['vol_folder'] / c['folder'] / '页-00-扉页'
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / '扉页.png'
        if out.exists() and out.stat().st_size > 10000 and not a.force:
            skipped += 1
            continue
        cmd = ['/usr/bin/python3', str(TITLE_SCRIPT), '--out', str(out),
               '--title', c['title'], '--no', str(no),
               '--kicker', f"第{c['cn']}回",
               '--en', f"CH.{no:02d} · {c['en']}",
               '--style', 'vertical', '--ghost',
               '--face-font', SONGTI, '--w', '1088', '--h', '1536',
               '--paper', '#F4EFE4', '--ink', '#16171B', '--accent', '#B33A2B']
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f'✗ ch{no:02d} 扉页失败: {r.stderr[-300:]}')
            continue
        made += 1
        print(f'✓ ch{no:02d} 《{c["title"]}》 扉页')
    print(f'DONE made={made} skipped={skipped}')


if __name__ == '__main__':
    main()
