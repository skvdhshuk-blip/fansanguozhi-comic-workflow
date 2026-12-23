#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验章节 story JSON（结构 + 提示词规则 + 离线气泡排版模拟）。

用法：
  /usr/bin/python3 validate_story.py story/ch90.json [更多文件...]
  /usr/bin/python3 validate_story.py --no-sim story/ch90.json    # 只查结构不模拟排版
退出码：0 = 无错误（允许有 warning）；1 = 有 error。
"""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402


def main():
    args = sys.argv[1:]
    do_sim = True
    if '--no-sim' in args:
        do_sim = False
        args.remove('--no-sim')
    if not args:
        sys.exit(__doc__)
    bad = 0
    for fp in args:
        p = pathlib.Path(fp)
        try:
            data = json.loads(p.read_text(encoding='utf-8'))
        except Exception as e:
            print(f"✗ {p}: JSON 解析失败 {e}")
            bad += 1
            continue
        errors, warnings, lens = common.validate_story(data, simulate_geometry=do_sim)
        print(f"{'✓' if not errors else '✗'} {p.name}  ch{data.get('no')} 《{data.get('title')}》  页面 {len(data.get('pages') or [])}  prompts={lens}")
        for e in errors:
            print("  ERROR:", e)
        for w in warnings:
            print("  warn :", w)
        if errors:
            bad += 1
    sys.exit(0 if bad == 0 else 1)


if __name__ == '__main__':
    main()
