#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《反三国志》自动质检汇总：尺寸 / 文件齐全 / report 校验 / 提示词规则 / 气泡占比，输出 质检汇总.md。

用法：/usr/bin/python3 make_qc.py --vol 1
"""
import argparse
import json
import pathlib
import re
import sys
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import common  # noqa: E402

CN_RE = re.compile(r'[\u4e00-\u9fff]')
BANNED_RE = re.compile(r'Japanese|anime|\bmanga\b|screentone|halftone|speed ?lines|impact (frame|shading)|'
                       r'glossy|vivid|spiky hair|large expressive eyes|exaggerated manga', re.I)


def page_dir(ch, i):
    for sub in ('页-%02d' % i, '页-%d' % i):
        p = ch / sub
        if p.exists():
            return p
    return ch / ('页-%02d' % i)


def check_page(c, i):
    ch = common.VOL / c['vol_folder'] / c['folder']
    pdir = page_dir(ch, i)
    issues = []
    rec = {'no': c['no'], 'page': i, 'dir': str(pdir), 'issues': issues}
    for fn in ('prompt.txt', '气泡表.json', '无字页.png', '成品页.png', '成品页.report.json'):
        if not (pdir / fn).exists():
            issues.append(f'缺 {fn}')
    if (pdir / '无字页.png').exists():
        try:
            w = Image.open(pdir / '无字页.png').size
            rec['wuzi_size'] = w
            if tuple(w) != (1088, 1536):
                issues.append(f'无字页尺寸 {w}')
        except Exception as e:
            issues.append(f'无字页打不开 {e}')
    if (pdir / '成品页.png').exists():
        try:
            w = Image.open(pdir / '成品页.png').size
            rec['final_size'] = w
            if tuple(w) != (1088, 1582):
                issues.append(f'成品页尺寸 {w}')
        except Exception as e:
            issues.append(f'成品页打不开 {e}')
    if (pdir / 'prompt.txt').exists():
        txt = (pdir / 'prompt.txt').read_text(encoding='utf-8')
        rec['prompt_chars'] = len(txt)
        if CN_RE.search(txt):
            issues.append('prompt 含中文')
        for need in ('STYLE:', 'SETTING:', 'TEXT RULE:', 'new-Guofeng ink-line style', 'no chibi'):
            if need not in txt:
                issues.append(f'prompt 缺 {need}')
        if 'Leave clean low-detail empty areas' not in txt:
            issues.append('prompt 缺留白句')
        m = BANNED_RE.search(txt)
        if m:
            issues.append(f'prompt 含日漫词 {m.group(0)!r}')
        n_panels = len(re.findall(r'^PANEL \d+ \(', txt, flags=re.M))
        rec['panels'] = n_panels
        if n_panels not in (3, 4):
            issues.append(f'格数 {n_panels}')
    if (pdir / '气泡表.json').exists():
        try:
            spec = json.loads((pdir / '气泡表.json').read_text(encoding='utf-8'))
            rec['bubbles'] = len(spec.get('bubbles', []))
        except Exception as e:
            issues.append(f'气泡表解析失败 {e}')
    if (pdir / '成品页.report.json').exists():
        try:
            rep = json.loads((pdir / '成品页.report.json').read_text(encoding='utf-8'))
            rec['report_ok'] = bool(rep.get('ok'))
            rec['warnings'] = rep.get('warnings') or []
            if not rep.get('ok'):
                for w in rec['warnings']:
                    issues.append('lettering: ' + w)
            area = sum(b['box'][2] * b['box'][3] for b in rep.get('bubbles', []))
            rec['text_area_pct'] = round(area / (1088 * 1536) * 100, 2)
        except Exception as e:
            issues.append(f'report 解析失败 {e}')
    if (pdir / '无字页.meta.json').exists():
        try:
            meta = json.loads((pdir / '无字页.meta.json').read_text(encoding='utf-8'))
            rec['seed'] = meta.get('seed')
            rec['elapsed_s'] = meta.get('elapsed_s')
        except Exception:
            pass
    return rec


def check_title(c):
    ch = common.VOL / c['vol_folder'] / c['folder']
    p = ch / '页-00-扉页' / '扉页.png'
    issues = []
    if not p.exists():
        issues.append('缺 扉页.png')
    else:
        try:
            sz = Image.open(p).size
            if tuple(sz) != (1088, 1536):
                issues.append(f'扉页尺寸 {sz}')
        except Exception as e:
            issues.append(f'扉页打不开 {e}')
    return {'no': c['no'], 'exists': p.exists(), 'issues': issues, 'path': str(p)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--vol', type=int, default=1)
    a = ap.parse_args()
    rows = [c for c in common.CATALOG if c['vol'] == a.vol]
    vol_dir = common.VOL / rows[0]['vol_folder']
    out = vol_dir / '质检汇总.md'
    titles, pages = [], []
    npages = common.STORY_PAGES
    for c in rows:
        titles.append(check_title(c))
        for i in range(1, npages + 1):
            pages.append(check_page(c, i))
    complete = 0
    for c in rows:
        ps = [p for p in pages if p['no'] == c['no']]
        t = [x for x in titles if x['no'] == c['no']][0]
        if t['exists'] and all(('final_size' in p and tuple(p['final_size']) == (1088, 1582)) for p in ps):
            complete += 1
    total_warn = sum(len(p.get('warnings') or []) for p in pages)
    all_issues = []
    for t in titles:
        for x in t['issues']:
            all_issues.append(f'ch{t["no"]:02d} 扉页: {x}')
    for p in pages:
        for x in p['issues']:
            all_issues.append(f'ch{p["no"]:02d} P{p["page"]:02d}: {x}')
    # 卷首
    front = vol_dir / '00-卷首'
    for fn, size in (('封面.png', (1088, 1536)), ('目录-1.png', (1088, 1536))):
        p = front / fn
        if not p.exists():
            all_issues.append(f'卷首缺 {fn}')
        else:
            try:
                if tuple(Image.open(p).size) != size:
                    all_issues.append(f'卷首 {fn} 尺寸 {Image.open(p).size}')
            except Exception as e:
                all_issues.append(f'卷首 {fn} 打不开 {e}')
    prompts = [p['prompt_chars'] for p in pages if 'prompt_chars' in p]
    bubbles = [p['bubbles'] for p in pages if 'bubbles' in p]
    elapsed = [p['elapsed_s'] for p in pages if p.get('elapsed_s')]
    cov = [p.get('text_area_pct', 0) for p in pages]
    vol_no = a.vol
    lines = []
    lines.append(f'# 《反三国志》第{vol_no}卷《{common.VOL_TITLE[vol_no]}》· 质检汇总（自动校验）')
    lines.append('')
    lines.append(f'- 章节：{len(rows)} 回（每回 1 扉页 + {npages} 正文 = {len(rows) * (npages + 1)} 页；另卷首封面 1 + 目录 1 = 共 {len(rows) * (npages + 1) + 2} 页）')
    lines.append(f'- 完整成章：{complete}/{len(rows)}')
    lines.append(f'- 正文页：{len(pages)}；无字页 1088×1536、成品页 1088×1582 校验；lettering warnings 合计 {total_warn}')
    lines.append(f'- 提示词字数：min {min(prompts) if prompts else 0} / avg {round(sum(prompts)/max(1,len(prompts)))} / max {max(prompts) if prompts else 0}')
    lines.append(f'- 每页气泡数：min {min(bubbles) if bubbles else 0} / max {max(bubbles) if bubbles else 0}；气泡占页面积 max {max(cov) if cov else 0}%')
    if elapsed:
        lines.append(f'- 生图耗时（已记录 {len(elapsed)} 页）：avg {round(sum(elapsed)/len(elapsed),1)}s / max {max(elapsed)}s / 合计 {round(sum(elapsed)/60,1)} 分钟')
    lines.append('')
    lines.append('## 自动校验问题清单')
    lines.append('')
    if not all_issues:
        lines.append('- 无（全部页：文件齐全、尺寸正确、提示词规则齐备、无日漫词、lettering report ok、零警告）')
    else:
        for x in all_issues:
            lines.append(f'- {x}')
    lines.append('')
    lines.append('## 逐回逐页明细')
    lines.append('')
    heads = ' | '.join(f'P{i:02d}' for i in range(1, npages + 1))
    lines.append(f'| 回 | 扉页 | {heads} | 尺寸/校验 | 气泡/字数/种子/耗时 |')
    lines.append('|---|' + '---|' * (npages + 3))
    for c in rows:
        no = c['no']
        t = [x for x in titles if x['no'] == no][0]
        ps = {p['page']: p for p in pages if p['no'] == no}
        cells = ['✓' if t['exists'] else '✗']
        for i in range(1, npages + 1):
            p = ps[i]
            ok = (not p['issues']) and p.get('report_ok')
            cells.append('✓' if ok else f'⚠{len(p["issues"])}')
        sizes_ok = all(tuple(ps[i].get('final_size', ())) == (1088, 1582) for i in range(1, npages + 1)) and all(tuple(ps[i].get('wuzi_size', ())) == (1088, 1536) for i in range(1, npages + 1))
        det = []
        for i in range(1, npages + 1):
            p = ps[i]
            det.append(f'P{i:02d}:{p.get("bubbles","-")}泡/{p.get("prompt_chars","-")}字/seed {p.get("seed","-")}/{p.get("elapsed_s","-")}s')
        lines.append(f'| 第{c["cn"]}回 {c["title"]} | ' + ' | '.join(cells) + f' | {"尺寸/报告全过" if sizes_ok and all(not ps[i]["issues"] for i in range(1, npages + 1)) else "见问题清单"} | ' + '；'.join(det) + ' |')
    lines.append('')
    lines.append('> 本文件由 `pipeline/make_qc.py` 自动生成。目检记录见 `目检记录.md`。')
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f'✓ {out}  chapters={complete}/{len(rows)} issues={len(all_issues)} warnings={total_warn}')


if __name__ == '__main__':
    main()
