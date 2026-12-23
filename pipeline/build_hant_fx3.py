#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《反三國志》繁體版（CxC 利市集上架素材）建置腳本。

沿用《江山坤輿復》cxc/build_hant.py 的結構與版式：
來源：volumes/第X卷-卷名/<回目>/（页-00-扉页/扉页.png、页-0N/无字页.png + 气泡表.json；需先在本地生成 PNG 成品）
輸出：build/cxc-hant/（可用環境變數 CXC_HANT_OUT 覆蓋）
  - 作品封面.jpg（art/draft-D.jpg，1088×1088）
  - chapters/第一卷/01-省詐書水鏡留元直/001.jpg …（扉頁 + 正文逐頁，繁體重疊字 + 繁體頁腳）
  - 章節封面/01-省詐書水鏡留元直.jpg（每回一張 1:1）
  - extras/ 封面-第X卷.jpg、目錄-第X卷.jpg、反三國志-第X卷-卷名-繁體版.pdf
  - 上架資訊.json / 上架文案.md

執行：python3 pipeline/build_hant_fx3.py [--only vol1]
依賴：pillow、opencc-python-reimplemented、fonttools
不修改任何原始簡體檔案。
"""
import argparse
import importlib.util
import io
import json
import os
import pathlib
import subprocess
import sys
import time

import opencc
from PIL import Image, ImageDraw, ImageFont

FX3 = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(FX3))
import common  # noqa: E402

ROOT = FX3.parent  # 仓库根
COMIC = ROOT
OUT = pathlib.Path(os.environ.get('CXC_HANT_OUT', str(ROOT / 'build' / 'cxc-hant'))).resolve()
WORK = pathlib.Path(os.environ.get('CXC_HANT_WORK', str(ROOT / 'build' / '_build_trad'))).resolve()
SONGTI = '/System/Library/Fonts/Supplemental/Songti.ttc'
HIRA = '/System/Library/Fonts/Hiragino Sans GB.ttc'
TITLE_SCRIPT = ROOT / 'skills' / 'yemo-comic-generator' / 'scripts' / 'make_title.py'
TITLE_FONT = WORK / 'fonts' / 'SongtiTC-Bold.ttf'
PAPER, INK, ACCENT = (244, 239, 228), (58, 51, 42), (142, 47, 36)
W, H, BAR = 1088, 1536, 46
BOOK = '反三國志'
CN = '零一二三四五六七八九十'
VOL_META = {
    1: {'key': 'vol1', 'roman': 'I', 'num': '01', 'en': 'THE DRAGON RISES IN JINGXIANG'},
    2: {'key': 'vol2', 'roman': 'II', 'num': '02', 'en': "STORMS OVER CHANG'AN"},
    3: {'key': 'vol3', 'roman': 'III', 'num': '03', 'en': 'THE DECISIVE BATTLE OF LUOYANG'},
    4: {'key': 'vol4', 'roman': 'IV', 'num': '04', 'en': 'ONE REALM UNDER HEAVEN'},
}
BODY_Q = 86
TITLE_Q = 92

CC = opencc.OpenCC('s2tw')
# OpenCC s2tw 之後的專名修正（簡→繁誤轉）
FIXES = [
    ('伏後', '伏后'), ('皇後', '皇后'), ('太後', '太后'), ('後妃', '后妃'),
    ('範某', '范某'), ('範府', '范府'), ('範先生', '范先生'), ('範大人', '范大人'),
    ('樸', '朴'),
    ('不準', '不准'),
    ('佈防', '布防'),
    ('覆水', '復水'),
]


def to_hant(text):
    if not isinstance(text, str) or not text:
        return text
    s = CC.convert(text)
    for a, b in FIXES:
        s = s.replace(a, b)
    return s


def cn_num(n):
    if n <= 10:
        return CN[n]
    if n < 20:
        return '十' + CN[n - 10]
    t, o = divmod(n, 10)
    return CN[t] + '十' + (CN[o] if o else '')


def f_tc(size, bold=False):
    return ImageFont.truetype(SONGTI, size, index=2 if bold else 7)


def f_hira(size):
    return ImageFont.truetype(HIRA, size)


def jpeg_save(im, path, quality):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.convert('RGB').save(path, 'JPEG', quality=quality, optimize=True, subsampling=1)
    return path


def ensure_title_font():
    if TITLE_FONT.exists():
        return TITLE_FONT
    from fontTools.ttLib import TTCollection
    TITLE_FONT.parent.mkdir(parents=True, exist_ok=True)
    pick = None
    for f in TTCollection(SONGTI).fonts:
        nm = f['name'].getDebugName(4) or ''
        if 'Songti TC' in nm and 'Bold' in nm:
            pick = f
            break
    if pick is None:
        raise RuntimeError('Songti.ttc 找不到 Songti TC Bold')
    pick.save(str(TITLE_FONT))
    return TITLE_FONT


def check_glyphs(font_path, text, label):
    from fontTools.ttLib import TTFont
    cmap = TTFont(str(font_path)).getBestCmap()
    missing = sorted({c for c in text if ord(c) > 127 and ord(c) not in cmap})
    if missing:
        raise RuntimeError(f'{label} 字型缺字: {"".join(missing)}')


def add_footer_trad(letter_png, out_png, chapter, right, bar=BAR):
    src = Image.open(letter_png).convert('RGB')
    w, h = src.size
    canvas = Image.new('RGB', (w, h + bar), PAPER)
    canvas.paste(src, (0, 0))
    d = ImageDraw.Draw(canvas)
    d.line([(0, h), (w, h)], fill=ACCENT, width=2)
    margin = max(20, int(w * 0.026))
    fs = max(14, int(bar * 0.42))
    f, fb = f_tc(fs), f_tc(fs, bold=True)
    left = f'《{BOOK}》'
    mid = f' · {chapter}' if chapter else ''
    tw = d.textlength(left, font=fb)
    d.text((margin, h + bar / 2), left, font=fb, fill=INK, anchor='lm')
    if mid:
        d.text((margin + tw, h + bar / 2), mid, font=f, fill=INK, anchor='lm')
    if right:
        d.text((w - margin, h + bar / 2), right, font=f, fill=INK, anchor='rm')
    pathlib.Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)
    return canvas


EP_DESC = {
    1: '徐庶識破偽造家書，水鏡一笑點破；趙雲護母赴許都，關羽斷追兵。',
    2: '孫權誓雪父仇取江夏，甘寧先登斬呂公；劉表臨終讓荊州與劉備。',
    3: '周瑜獻借刀殺人之計誘曹操襲襄樊，曹操反用聲東擊西，明攻襄陽暗出合肥。',
    4: '張繡舊忿投江夏泄曹軍之謀；太史慈設伏小峴山，甘寧一箭射落樂進。',
    5: '周瑜水陸並進火燒大峴，陣前斥曹；張繡鐵騎破敵，張松暗攜西川地圖出城。',
    6: '張魯門徒夜殺張松奪圖；趙雲巡江截船得西川詳圖，夏侯淵取漢中耀武。',
    7: '曹操矯詔召馬騰，馬騰入許遇害；周瑜獻聯姻之策，劉備江東迎親。',
    8: '太史慈合肥中箭殉國；馬超盡起白甲之師，破長安、奪潼關，曹洪退守漢中。',
    9: '曹操親征潼關，倉舒殞命、龐德中箭；馬超退天水，諸葛亮乘勢伐蜀。',
    10: '馬超間道入蜀，會趙雲納成都；曹操帶劍逼宮，管寧憤而蹈海。',
    11: '曹操逼宮，伏后密授傳國璽，穆順間道送荊州；周瑜病逝，喬國老痛哭。',
    12: '孫夫人歸寧不返，留書託子；華歆入宮索璽，穆順、伏完殉節。',
    13: '曹操大宴銅雀臺，欲代漢稱帝；曹植直諫、曹丕逢迎，大笑「孤自帝自王」。',
    14: '孫夫人求歸不得，投江殉節；關羽發喪絕交，劉備縞素遙祭。',
    15: '吳蜀仇讎，曹操稱帝；漢魏禪讓，曹植出亡。',
    16: '曹操代漢稱帝、弒山陽公，劉備縞素興師；孔明升帳點將，馬超、黃忠取漢中，斬夏侯淵。',
    17: '魏延偷渡子午谷直取長安，馬超、姜維會師夾擊；夏侯懋敗死涇陽，徐晃棄潼關而走。',
    18: '曹操親征潼關，馬超雪恥奮戰奪其車蓋；龐統遣張飛、關興、張苞分路出宛洛，牽制曹軍。',
    19: '孔明遣馬岱回武威徵四郡西涼兵；馬超襲取上黨，魏延、王平渡河蕩定并州。',
    20: '賈詡赴江東說孫權出兵援曹；呂蒙令軍士白衣扮商船，溯江西上暗襲巴陵。',
    21: '呂蒙白衣船偷渡，趙雲截江火攻大破吳軍；龐統巡城識向寵之才。',
    22: '法正勸進，劉備授關羽出兵；張飛血戰奪下方城，關羽兵威震懾河北，曹仁曹洪退守葉縣。',
    23: '曹操議遷都幽州，司馬懿諫止，遂還許下；馬岱徵得西涼新軍出關，馬超夜渡白河大破張郃。',
    24: '孫權兩路攻荊州，馬超、張飛分頭迎擊；趙雲大破呂蒙水軍，向寵血戰奪還江夏。',
    25: '法正聯銜勸進，劉玄德正位漢中王；諸葛亮誓師長安，六路伐魏，關羽北出宛洛。',
    26: '孔明三路伐魏：黃忠大破徐晃取閿鄉，姜維設計賺曹真；魏延、馬超並進，兵臨洛陽。',
    27: '諸葛瞻、關索越險奪取龍門；司馬師、司馬昭劫營少室，馬超回救宜陽，斬纜斷浮橋。',
    28: '張遼反攻圍困方城，龐士元將計就計，馬超輕騎襲郟鄏；關羽救至，張遼連夜退兵。',
    29: '劉備移駕荊州坐鎮；蔡瑁、張允暗通東吳，趙雲斬之；徐盛襲沔陽，趙雲、馬雲騄還救大破之。',
    30: '趙雲、徐盛、甘寧大戰仙桃鎮，馬雲騄刺死胡車兒；徐庶遣關平、周倉皂角市縱火，奪夏口。',
}

WORK_DESC = (
    '東漢末年，天下大亂。周大荒翻案三國：徐庶不落曹營，伏后密授傳國璽，劉備早得荊襄；'
    '馬超間道入蜀，諸葛亮坐鎮籌謀；關羽、張飛、趙雲並肩征戰，終由荊襄而長安、而洛陽，一統山河。\n\n'
    '改編自周大荒《反三國演義》，全書四卷六十回，新國風墨線畫風，傳統頁漫左翻，全年齡向。'
)


def _story_pages(no):
    """每回正文页数（读 story JSON；缺文件时回退到 common.STORY_PAGES）。"""
    p = common.STORY / f'ch{no:02d}.json'
    try:
        return len(json.loads(p.read_text(encoding='utf-8'))['pages'])
    except Exception:
        return common.STORY_PAGES


def load_plan():
    vols = []
    seq = 0
    for v in (1, 2, 3, 4):
        meta = VOL_META[v]
        rows = [c for c in common.CATALOG if c['vol'] == v]
        vol_label = to_hant(rows[0]['vol_folder'].split('-')[0])
        vol_name = to_hant(rows[0]['vol_title'])
        vol_folder = rows[0]['vol_folder']
        ep_list = []
        for c in rows:
            seq += 1
            title_t = to_hant(c['title'])
            sub_t = to_hant(c['subtitle'])
            ep_list.append({
                'seq': seq, 'no': c['no'], 'label_t': f'第{cn_num(c["no"])}回',
                'title_t': title_t, 'sub_t': sub_t, 'en': c['en'],
                'folder': c['folder'], 'dir': common.VOL / vol_folder / c['folder'],
                'pages': 1 + _story_pages(c['no']),
            })
        ch_pages = sum(e['pages'] for e in ep_list)
        cur = 3
        for e in ep_list:
            e['page_start'] = cur
            e['page_end'] = cur + e['pages'] - 1
            cur += e['pages']
        vols.append({
            'key': meta['key'], 'vol': v, 'label': vol_label, 'vol_name': vol_name,
            'en': meta['en'], 'roman': meta['roman'], 'num': meta['num'],
            'footer_right': f'{vol_label} · {vol_name}',
            'toc_footer_right': f'全卷 {len(ep_list)} 回 · {ch_pages} 頁',
            'episodes': ep_list, 'total_pages': 2 + ch_pages,
        })
    return vols


def make_title_page(ep, png_out):
    png_out.parent.mkdir(parents=True, exist_ok=True)
    font = ensure_title_font()
    check_glyphs(font, ep['title_t'] + ep['label_t'], f'title {ep["title_t"]}')
    cmd = ['/usr/bin/python3', str(TITLE_SCRIPT), '--out', str(png_out),
           '--title', ep['title_t'], '--no', str(ep['no']), '--kicker', ep['label_t'],
           '--en', f'EP.{ep["no"]:02d} · {ep["en"]}', '--style', 'vertical', '--ghost',
           '--face-font', str(font), '--w', str(W), '--h', str(H)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f'title page failed {ep["label_t"]}: {r.stderr[-300:]}')
    return png_out


def _mt():
    spec = importlib.util.spec_from_file_location('yemo_make_title', str(TITLE_SCRIPT))
    mt = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mt)
    return mt


def make_cover(out_png, title, vol_label, num, en):
    mt = _mt()
    font = ensure_title_font()
    check_glyphs(font, BOOK + vol_label + title, f'cover {title}')
    ink = mt.hex2rgb('#16171B')
    accent = mt.hex2rgb('#B33A2B')
    paper = mt.hex2rgb('#F4EFE4')
    latin = mt.pick(mt.LATIN['serif']) or str(font)
    typ = mt.Type(str(font), latin, 'serif')
    m = int(W * 0.089)
    img = mt.make_paper(W, H, paper).convert('RGBA')
    d = ImageDraw.Draw(img)
    size = mt.fit_v(title, typ, int(W * 0.24), H - 380)
    col_x = W - m - size * 0.62
    y0 = int(H * 0.10)
    stroke = max(2, size // 26)
    y_end = typ.vertical(img, col_x, y0, title, size, ink, stroke)
    d = ImageDraw.Draw(img)
    rule_x = col_x - size * 1.45
    d.rectangle([rule_x, y0 + size * 0.10, rule_x + 5, y_end - size * 0.42], fill=accent)
    cx, cs = 330, 72
    for i, ch in enumerate(BOOK):
        typ.draw(d, (cx, 222 + i * 102.8), ch, cs, ink, 0, 'c')
    typ.draw(d, (cx, 759), '·', 56, ink, 0, 'c')
    for i, ch in enumerate(vol_label):
        typ.draw(d, (cx, 887 + i * 102.8), ch, cs, ink, 0, 'c')
    gf = typ.latin(int(H * 0.30))
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((m - 10, H - 240), num, font=gf, fill=accent + (30,), anchor='ls')
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)
    es = int(min(W, H) * 0.026)
    fe = typ.latin(es)
    ew = d.textlength(en, font=fe)
    if ew > W - m * 2:
        es = int(es * (W - m * 2) / ew)
        fe = typ.latin(es)
        ew = d.textlength(en, font=fe)
    d.text((m, H - 96), en, font=fe, fill=ink, anchor='lm')
    d.line([(m, H - 96 - es * 1.7), (m + min(ew, W - m * 2), H - 96 - es * 1.7)], fill=accent, width=3)
    pathlib.Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    img.convert('RGB').save(out_png)
    return out_png


def make_chapter_cover(ep, vol, out_png):
    mt = _mt()
    font = ensure_title_font()
    text = BOOK + vol['label'] + vol['vol_name'] + ep['label_t'] + ep['title_t']
    check_glyphs(font, text, f"chapter cover {ep['title_t']}")
    S = 1088
    ink = mt.hex2rgb('#16171B')
    accent = mt.hex2rgb('#B33A2B')
    paper = mt.hex2rgb('#F4EFE4')
    latin = mt.pick(mt.LATIN['serif']) or str(font)
    typ = mt.Type(str(font), latin, 'serif')
    m = int(S * 0.089)
    img = mt.make_paper(S, S, paper).convert('RGBA')
    size = mt.fit_v(ep['title_t'], typ, int(S * 0.23), S - 260)
    col_x = S - m - size * 0.62
    y0 = 100
    stroke = max(2, size // 26)
    y_end = typ.vertical(img, col_x, y0, ep['title_t'], size, ink, stroke)
    d = ImageDraw.Draw(img)
    rule_x = col_x - size * 1.45
    d.rectangle([rule_x, y0 + size * 0.10, rule_x + 5, y_end - size * 0.42], fill=accent)
    cols = [(vol['label'], vol['vol_name'], False), (ep['label_t'], '', True)]
    cx0, step_x = 205, 150
    for i, (lab, name, is_ep) in enumerate(cols):
        cx = cx0 + i * step_x
        y = typ.vertical(img, cx, int(S * 0.135), lab, 40 if not is_ep else 44,
                         accent if is_ep else ink, 0)
        if name:
            typ.vertical(img, cx, y + 26, name, 50, ink, 0)
    gf = typ.latin(int(S * 0.22))
    layer = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((m - 10, S - 190), f"{ep['no']:02d}", font=gf,
                               fill=accent + (30,), anchor='ls')
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)
    en = f"EP.{ep['no']:02d} · {ep['en']}"
    es = int(S * 0.026)
    fe = typ.latin(es)
    ew = d.textlength(en, font=fe)
    if ew > S - m * 2:
        es = int(es * (S - m * 2) / ew)
        fe = typ.latin(es)
        ew = d.textlength(en, font=fe)
    d.text((m, S - 96), en, font=fe, fill=ink, anchor='lm')
    d.line([(m, S - 96 - es * 1.7), (m + min(ew, S - m * 2), S - 96 - es * 1.7)], fill=accent, width=3)
    pathlib.Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    img.convert('RGB').save(out_png)
    return out_png


def dotted_width(draw, x0, x1, y, color, step=12, r=1):
    x = x0
    while x < x1:
        draw.ellipse([x, y - r, x + r * 2, y + r], fill=color)
        x += step


def make_toc(vol, out_png):
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    d.text((W - 96, 84), '01 / 01', font=f_hira(20), fill=(150, 140, 124), anchor='rt')
    d.text((96, 96), '目 錄', font=f_tc(92, True), fill=INK)
    d.text((100, 214), 'C O N T E N T S', font=f_hira(24), fill=ACCENT)
    d.line([(96, 266), (W - 96, 266)], fill=ACCENT, width=3)
    d.line([(96, 274), (W - 96, 274)], fill=(210, 200, 182), width=1)
    eps = vol['episodes']
    n = len(eps)
    top, bottom = 330, H - 150
    row_h = min(176, (bottom - top) // n)
    for i, ep in enumerate(eps):
        y = top + i * row_h
        label = ep['label_t']
        d.text((100, y), label, font=f_tc(24, True), fill=ACCENT, anchor='ls')
        num_w = d.textlength(label, font=f_tc(24, True))
        tx = 100 + num_w + 26
        title = f"{ep['title_t']}　{ep['sub_t']}"
        d.text((tx, y), title, font=f_tc(29), fill=INK, anchor='ls')
        tw = d.textlength(title, font=f_tc(29))
        pno = str(ep['page_start'])
        pw = d.textlength(pno, font=f_hira(24))
        d.text((W - 100, y), pno, font=f_hira(24), fill=INK, anchor='rs')
        x0, x1 = tx + tw + 16, W - 100 - pw - 16
        if x1 > x0 + 20:
            dotted_width(d, x0, x1, y - 10, (176, 164, 144))
    d.line([(96, H - 96), (W - 96, H - 96)], fill=(210, 200, 182), width=1)
    d.text((96, H - 68), f'《{BOOK}》· {vol["label"]} {vol["vol_name"]}', font=f_tc(20), fill=(120, 110, 96), anchor='ls')
    d.text((W - 96, H - 68), vol['toc_footer_right'], font=f_hira(20), fill=(120, 110, 96), anchor='rs')
    pathlib.Path(out_png).parent.mkdir(parents=True, exist_ok=True)
    im.save(out_png)
    return out_png


class PdfWriter:
    def __init__(self):
        self.objs = [None]

    def add(self, data):
        self.objs.append(data)
        return len(self.objs) - 1

    def set(self, i, data):
        self.objs[i] = data


def build_pdf_from_jpegs(jpegs, out_path, pdf_title):
    pw, ph = 595.0, 842.0
    w = PdfWriter()
    catalog_id = w.add(None)
    pages_id = w.add(None)
    page_ids = []
    for jp in jpegs:
        jp = pathlib.Path(jp)
        data = jp.read_bytes()
        with Image.open(jp) as im:
            iw, ih = im.size
        img_id = w.add(
            (f'<< /Type /XObject /Subtype /Image /Width {iw} /Height {ih} /ColorSpace /DeviceRGB '
             f'/BitsPerComponent 8 /Filter /DCTDecode /Length {len(data)} >>\nstream\n').encode()
            + data + b'\nendstream')
        scale = min(pw / iw, ph / ih)
        dw, dh = iw * scale, ih * scale
        ox, oy = (pw - dw) / 2, (ph - dh) / 2
        content = f'q {dw:.3f} 0 0 {dh:.3f} {ox:.3f} {oy:.3f} cm /Im0 Do Q\n'.encode()
        cid = w.add(f'<< /Length {len(content)} >>\nstream\n'.encode() + content + b'endstream')
        pid = w.add(
            (f'<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {pw} {ph}] '
             f'/Resources << /XObject << /Im0 {img_id} 0 R >> >> /Contents {cid} 0 R >>').encode())
        page_ids.append(pid)
    kids = ' '.join(f'{p} 0 R' for p in page_ids)
    w.set(pages_id, f'<< /Type /Pages /Count {len(page_ids)} /Kids [{kids}] >>'.encode())
    w.set(catalog_id, f'<< /Type /Catalog /Pages {pages_id} 0 R >>'.encode())
    out = io.BytesIO()
    out.write(b'%PDF-1.5\n%\xe2\xe3\xcf\xd3\n')
    title_hex = 'FEFF' + pdf_title.encode('utf-16-be').hex().upper()
    info_id = w.add(f'<< /Title <{title_hex}> /Author (WH) /Producer (fx3-hant) '
                    f'/CreationDate (D:{time.strftime("%Y%m%d%H%M%S")}) >>'.encode())
    offsets = [0] * len(w.objs)
    for i in range(1, len(w.objs)):
        offsets[i] = out.tell()
        out.write(f'{i} 0 obj\n'.encode())
        out.write(w.objs[i])
        out.write(b'\nendobj\n')
    xref = out.tell()
    out.write(f'xref\n0 {len(w.objs)}\n'.encode())
    out.write(b'0000000000 65535 f \n')
    for i in range(1, len(w.objs)):
        out.write(f'{offsets[i]:010d} 00000 n \n'.encode())
    out.write(f'trailer\n<< /Size {len(w.objs)} /Root {catalog_id} 0 R /Info {info_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    out_path = pathlib.Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(out.getvalue())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', default='', help='只處理某一卷（vol1/vol2/vol3/vol4）')
    ap.add_argument('--no-pdf', action='store_true')
    args = ap.parse_args()
    for p in (OUT, WORK):
        p.mkdir(parents=True, exist_ok=True)
    vols = load_plan()
    if args.only:
        vols = [v for v in vols if v['key'] == args.only]
    ensure_title_font()

    pages_meta = []
    issues = []
    geom_diffs = []
    t0 = time.time()

    for vol in vols:
        cover_png = WORK / 'covers' / f"{vol['key']}_cover.png"
        make_cover(cover_png, vol['vol_name'], vol['label'], vol['num'],
                   f"VOLUME {vol['roman']} · {vol['en']}")
        cover_jpg = jpeg_save(Image.open(cover_png), OUT / 'extras' / f"封面-{vol['label']}.jpg", TITLE_Q)
        toc_png = WORK / 'toc' / f"{vol['key']}_toc.png"
        make_toc(vol, toc_png)
        toc_jpg = jpeg_save(Image.open(toc_png), OUT / 'extras' / f"目錄-{vol['label']}.jpg", TITLE_Q)
        pdf_pages = [cover_jpg, toc_jpg]

        for ep in vol['episodes']:
            ep_dir = OUT / 'chapters' / vol['label'] / f"{ep['no']:02d}-{ep['title_t']}"
            if ep_dir.exists():
                for old in ep_dir.glob('*.jpg'):
                    old.unlink()
            ep_dir.mkdir(parents=True, exist_ok=True)
            tpng = WORK / 'titles' / f"{vol['key']}_ep{ep['no']:02d}.png"
            make_title_page(ep, tpng)
            tp_jpg = jpeg_save(Image.open(tpng), ep_dir / '001.jpg', TITLE_Q)
            pdf_pages.append(tp_jpg)
            idx = 1
            footer_right = vol['footer_right']
            footer_chapter = f"{ep['label_t']} {ep['title_t']}"
            for pno in range(1, ep['pages']):
                pdir = ep['dir'] / f'页-{pno:02d}'
                wuzi = pdir / '无字页.png'
                spec_src = pdir / '气泡表.json'
                if not wuzi.exists() or not spec_src.exists():
                    raise FileNotFoundError(f'missing source {pdir}')
                spec = json.loads(spec_src.read_text(encoding='utf-8'))
                for b in spec.get('bubbles', []):
                    for k in ('speaker', 'text'):
                        if isinstance(b.get(k), str):
                            b[k] = to_hant(b[k])
                spec_out = WORK / 'specs' / vol['key'] / f"ch{ep['no']:02d}_p{pno}.json"
                spec_out.parent.mkdir(parents=True, exist_ok=True)
                spec_out.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding='utf-8')
                lettered = WORK / 'lettered' / vol['key'] / f"ch{ep['no']:02d}_p{pno}.png"
                lettered.parent.mkdir(parents=True, exist_ok=True)
                rep = common.L.process(str(wuzi), str(spec_out), str(lettered))
                final_png = WORK / 'final' / vol['key'] / f"ch{ep['no']:02d}_p{pno}.png"
                final_png.parent.mkdir(parents=True, exist_ok=True)
                add_footer_trad(lettered, final_png, footer_chapter, footer_right)
                idx += 1
                jp = jpeg_save(Image.open(final_png), ep_dir / f'{idx:03d}.jpg', BODY_Q)
                pdf_pages.append(jp)

                warnings = (rep or {}).get('warnings') or []
                ok = bool((rep or {}).get('ok'))
                if not ok or warnings:
                    issues.append({'vol': vol['key'], 'ch': ep['no'], 'page': pno,
                                   'ok': ok, 'warnings': warnings})
                orep_path = pdir / '成品页.report.json'
                if orep_path.exists():
                    orep = json.loads(orep_path.read_text(encoding='utf-8'))
                    og = [(b.get('box'), b.get('font_size'), len(b.get('lines', []))) for b in orep.get('bubbles', [])]
                    ng = [(b.get('box'), b.get('font_size'), len(b.get('lines', []))) for b in (rep or {}).get('bubbles', [])]
                    if og != ng:
                        geom_diffs.append({'vol': vol['key'], 'ch': ep['no'], 'page': pno})
                pages_meta.append({
                    'vol': vol['key'], 'ep': ep['no'], 'page': pno,
                    'ok': ok, 'warnings': warnings, 'bubbles': len((rep or {}).get('bubbles', [])),
                    'size': (rep or {}).get('size'),
                })
            got = len(list(ep_dir.glob('*.jpg')))
            if got != ep['pages']:
                issues.append({'ep': f"{vol['key']} ep{ep['no']}", 'got': got, 'expect': ep['pages']})
            print(f"✓ {vol['label']} {ep['label_t']} {ep['title_t']}: {got} 頁", flush=True)

        if not args.no_pdf:
            pdf_name = f"反三國志-{vol['label']}-{vol['vol_name']}-繁體版.pdf"
            build_pdf_from_jpegs(pdf_pages, OUT / 'extras' / pdf_name, f"{BOOK} {vol['label']} {vol['vol_name']}（繁體版）")
            print(f"✓ PDF {pdf_name}: {len(pdf_pages)} 頁", flush=True)

    # 章節封面（CxC 1:1，每回一張）
    chapter_covers = {}
    for vol in load_plan():
        if args.only and vol['key'] != args.only:
            continue
        for ep in vol['episodes']:
            ccpng = WORK / 'covers' / f"chapter_{ep['seq']:02d}.png"
            make_chapter_cover(ep, vol, ccpng)
            ccjpg = jpeg_save(Image.open(ccpng),
                              OUT / '章節封面' / f"{ep['seq']:02d}-{ep['title_t']}.jpg", TITLE_Q)
            chapter_covers[ep['seq']] = str(ccjpg.relative_to(OUT))
            print(f"✓ 章節封面 {ep['seq']:02d} {ep['label_t']} {ep['title_t']}", flush=True)

    # 作品封面：優先用已合成的 art/draft-D.jpg
    art_cover = ROOT / 'art' / 'draft-D.jpg'
    if art_cover.exists():
        jpeg_save(Image.open(art_cover), OUT / '作品封面.jpg', 95)

    # 上架資訊（--only 模式下只列本次處理的卷；全量建置時自動覆蓋為四卷 60 回）
    chapters_meta = []
    for vol in vols:
        for ep in vol['episodes']:
            chapters_meta.append({
                'order': ep['seq'],
                'chapter_name': f"{vol['label']} {ep['label_t']} {ep['title_t']}",
                'folder': f"chapters/{vol['label']}/{ep['no']:02d}-{ep['title_t']}",
                'cover': chapter_covers[ep['seq']],
                'pages': ep['pages'],
                'description': EP_DESC.get(ep['no'], f"{ep['title_t']}　{ep['sub_t']}"),
                'en': ep['en'],
            })
    info = {
        'platform': 'CxC 創利市集 (cxc.today)',
        'work_title': BOOK,
        'category': '漫畫',
        'format': '多回連載',
        'language': '中文',
        'rating': '全年齡向',
        'audience': '少年向',
        'reading_direction': '頁漫 / 左翻',
        'creation_type': '原創（改編自周大荒《反三國演義》，公有領域）',
        'cxc_book_types': ['長篇劇情', '古風/仙俠', '冒險/勵志'],
        'tags': ['原創', '古風', '古風武俠', '古代題材', '劇情', '冒險', '長篇', '宮廷權謀'],
        'summary': WORK_DESC,
        'cover': '作品封面.jpg',
        'chapters': chapters_meta,
        'total_chapters': len(chapters_meta),
        'total_pages': sum(c['pages'] for c in chapters_meta),
    }
    (OUT / '上架資訊.json').write_text(json.dumps(info, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    md = []
    md.append(f"# 《{BOOK}》CxC 上架資訊（繁體版）\n")
    md.append(f"- 作品名稱：{BOOK}")
    md.append("- 作品類別：漫畫 ｜ 篇幅：多回")
    md.append("- 創作類型：原創（改編自周大荒《反三國演義》，公有領域）")
    md.append("- 分級：全年齡向 ｜ 客群：少年向 ｜ 語言：中文")
    md.append("- 閱讀方向：頁漫・左翻")
    md.append("- 作品分類：" + "、".join(info['cxc_book_types']))
    md.append("- 標籤：" + "、".join(info['tags']))
    md.append("- 封面：`作品封面.jpg`（1088×1088，1:1）")
    md.append(f"- 章節：{len(chapters_meta)} 話，共 {info['total_pages']} 頁；每話另有 1:1 章節封面（`章節封面/`）\n")
    md.append("## 作品簡介（可直接貼上）\n\n```\n" + WORK_DESC + "\n```\n")
    md.append("## 章節上傳順序與名稱（章節名稱 ≤50 字）\n")
    md.append("| 順序 | 章節名稱 | 頁數 | 章節描述（≤50 字） | 章節封面 | 資料夾 |")
    md.append("|---|---|---|---|---|---|")
    for c in chapters_meta:
        md.append(f"| {c['order']} | {c['chapter_name']} | {c['pages']} | {c['description']} | `{c['cover']}` | `{c['folder']}` |")
    md.append("\n- 每話資料夾內 `001.jpg` 為扉頁，其後為正文逐頁圖（1088×1582 JPEG）。")
    md.append("- 章節封面：`章節封面/` 內每話一張 1088×1088 JPEG（1:1）。")
    md.append("- 章節設定建議：作品格式＝頁漫；翻頁模式＝左翻；分級＝全年齡向；銷售狀態＝免費觀看。")
    (OUT / '上架文案.md').write_text('\n'.join(md) + '\n', encoding='utf-8')

    (WORK / 'build_report.json').write_text(json.dumps({
        'pages_rendered': len(pages_meta),
        'issues': issues,
        'geometry_diffs': geom_diffs,
        'elapsed_sec': round(time.time() - t0, 1),
    }, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"DONE pages={len(pages_meta)} issues={len(issues)} geom_diffs={len(geom_diffs)} in {time.time()-t0:.1f}s", flush=True)
    if issues:
        print(json.dumps(issues[:10], ensure_ascii=False, indent=1))
    if geom_diffs:
        print('geom_diffs sample:', geom_diffs[:10])


if __name__ == '__main__':
    main()
