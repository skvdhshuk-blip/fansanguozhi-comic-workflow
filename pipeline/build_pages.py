#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 story/chNN.json 生成《反三国志》章节页面文件：prompt.txt / 气泡表.json / 分镜脚本.md。

用法：
  /usr/bin/python3 build_pages.py --chapters 1-15
  /usr/bin/python3 build_pages.py --chapters 1,2,3
  /usr/bin/python3 build_pages.py --all
  /usr/bin/python3 build_pages.py --chapters 1 --simulate
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402


def parse_chapters(spec, all_flag):
    if all_flag:
        return [c['no'] for c in common.CATALOG]
    out = []
    for part in spec.split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-')
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def chapter_dir(c):
    return common.VOL / c['vol_folder'] / c['folder']


def right_label(c):
    return f"第{'一二三四'[c['vol'] - 1]}卷 · {c['vol_title']}"


def make_storyboard_md(chapter, data, page_artifacts):
    c = chapter
    lines = [f"# 第{c['cn']}回 {c['full_title']} · 分镜脚本", ""]
    lines += [
        f"- **书名**：《反三国志》（原著：周大荒《反三国演义》）",
        f"- **章节来源**：`{c.get('file', 'chapters/' + c['folder'] + '.txt')}`（原著文本，未收录本仓库）",
        f"- **卷次**：第{'一二三四'[c['vol'] - 1]}卷 {c['vol_title']} · 第{c['cn']}回",
        "- **画风**：新国风墨线历史漫画（与《江山坤舆复》同源：细墨线、低饱和青蓝灰＋暖火光、纸纹质感、写实 6.5 头身）",
        "- **文字模式**：C 全后加 —— `无字页.png` + `气泡表.json` → `comic_lettering.py` → `成品页.png` → `add_footer_fx3.py` 加页脚",
        "- **页规格**：1088×1536 竖页（成品页加 46px 页脚后 1088×1582；扉页 1088×1536 不加页脚）",
        f"- **页脚**：左「《反三国志》· 第{c['cn']}回 {c['title']}」／右「{right_label(c)}」",
        "",
        f"**本回一句话**：{data.get('summary', '')}",
        "",
        "## 页清单",
        "",
        "| 页 | 内容 | 版式 | seed | 状态 |",
        "|---|---|---|---|---|",
        f"| P00 | 扉页《{c['title']}》 | 章节扉页 vertical | — | 已出（`页-00-扉页/扉页.png`） |",
    ]
    for i, page in enumerate(data['pages'], 1):
        pid = page.get('page', f'P{i:02d}')
        st = '已出' if (chapter_dir(c) / f'页-{i:02d}' / '成品页.png').exists() else '待出'
        lines.append(f"| {pid} | {page.get('title_cn', '')} | {page.get('layout_id', '')} {page.get('layout_name', '')}（{len(page['panels'])}格） | {c['no']*100 + i} | {st} |")
    lines += ["", "---", "", "## 逐页分镜", ""]
    for i, page in enumerate(data['pages'], 1):
        pid = page.get('page', f'P{i:02d}')
        spec = common.make_spec(data, page)
        prompt = common.build_prompt(data, page)
        lines.append(f"### {pid} · {page.get('title_cn', '')}")
        lines.append("")
        lines.append(f"- **版式**：{page.get('layout_id', '')} {page.get('layout_name', '')}（{len(page['panels'])} 格）")
        lines.append(f"- **场次**：{page.get('setting_cn', '') or page.get('setting_en', '')[:80]}")
        lines.append("")
        lines.append("| 格 | 位置 | 画面描述（英） |")
        lines.append("|---|---|---|")
        for pi, p in enumerate(page['panels'], 1):
            lines.append(f"| {pi} | {p['pos']} | {p['desc'][:160].replace('|', '/')}… |")
        lines += ["", "**旁白 / 对白**（气泡表，按读序）", "", "| 序 | 说话人 | 样式 | 台词 |", "|---|---|---|---|"]
        for bi, b in enumerate(page['bubbles'], 1):
            bstyle = 'bare(入画)' if b.get('bare_box') else b.get('style', 'round')
            lines.append(f"| {bi} | {b.get('speaker', '')} | {bstyle} | {b['text'].replace(chr(10), ' / ')} |")
        lines += ["", "**整页英文提示词**（与 `页-%02d/prompt.txt` 同步）" % i, "", "```", prompt.strip(), "```", ""]
        lines.append("**气泡表坐标**")
        lines.append("")
        lines.append("| 序 | 说话人 | 样式 | 位置 (x,y) | 实测 box | face | tail.to |")
        lines.append("|---|---|---|---|---|---|---|")
        rep = page_artifacts.get(pid, {}).get('report')
        boxes = rep['bubbles'] if rep else []
        for bi, b in enumerate(spec['bubbles']):
            box = boxes[bi]['box'] if bi < len(boxes) else None
            lines.append(f"| {bi+1} | {b.get('speaker', '')} | {b.get('style', '')} | {b.get('x')}, {b.get('y')} | {box} | {b.get('face')} | {b.get('tail', {}).get('to') if b.get('tail') else None} |")
        lines += ["", "**尺寸 / 种子**：1088×1536，seed %d" % (c['no'] * 100 + i), "", "---", ""]
    lines += [
        "## 复现命令",
        "",
        "```bash",
        f'cd "volumes/{c["vol_folder"]}/{c["folder"]}/页-01"   # 页-02 … 页-{common.STORY_PAGES:02d} 同',
        '/usr/bin/python3 "../../../../pipeline/strata_image.py" --prompt-file prompt.txt --size 1088x1536 --seed %d --out 无字页.png' % (c['no'] * 100 + 1),
        '/usr/bin/python3 "../../../../pipeline/comic_lettering.py" --page 无字页.png --spec 气泡表.json --out 成品页.png',
        f'/usr/bin/python3 "../../../../pipeline/add_footer_fx3.py" --in 成品页.png --out 成品页.png --chapter "第{c["cn"]}回 {c["title"]}" --right "{right_label(c)}"',
        "```",
        "",
        "> 由 `pipeline/build_pages.py` 依据 `volumes/story/ch%02d.json` 自动生成。" % c['no'],
    ]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapters', default='')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--simulate', action='store_true')
    a = ap.parse_args()
    nums = parse_chapters(a.chapters, a.all)
    if not nums:
        sys.exit("需要 --chapters 或 --all")
    for no in nums:
        c = common.CAT_BY_NO[no]
        story_path = common.STORY / f'ch{no:02d}.json'
        if not story_path.exists():
            print(f"skip ch{no:02d}: 缺 {story_path}")
            continue
        data = json.loads(story_path.read_text(encoding='utf-8'))
        errors, warnings, lens = common.validate_story(data, simulate_geometry=not a.simulate)
        if errors:
            print(f"✗ ch{no:02d} 校验错误：")
            for e in errors:
                print("   ERROR:", e)
            continue
        ch_dir = chapter_dir(c)
        artifacts = {}
        for i, page in enumerate(data['pages'], 1):
            pid = page.get('page', f'P{i:02d}')
            prompt = common.build_prompt(data, page)
            spec = common.make_spec(data, page)
            spec, warns = common.optimize_spec(spec, f'ch{no:02d}_{pid}')
            clean = common.strip_internal(spec)
            if not a.simulate:
                pdir = ch_dir / f'页-{i:02d}'
                pdir.mkdir(parents=True, exist_ok=True)
                (pdir / 'prompt.txt').write_text(prompt, encoding='utf-8')
                (pdir / '气泡表.json').write_text(json.dumps(clean, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
            _, rep = common.simulate(spec, f'ch{no:02d}_{pid}_final')
            artifacts[pid] = {'report': rep}
            status = 'ok' if not warns else f'{len(warns)} warnings'
            print(f"ch{no:02d} {pid}: prompt={len(prompt)} chars, bubbles={len(clean['bubbles'])}, sim={status}")
            for w in warns:
                print("   -", w)
        if not a.simulate:
            (ch_dir / '分镜脚本.md').write_text(make_storyboard_md(c, data, artifacts), encoding='utf-8')
            print(f"✓ ch{no:02d} 《{c['title']}》 → {ch_dir}")


if __name__ == '__main__':
    main()
