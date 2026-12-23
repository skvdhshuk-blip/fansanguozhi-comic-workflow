#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""《反三国志》批量流水线公共模块：提示词拼装、气泡表生成、离线排版模拟与自动槽位修复。"""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import pathlib
import re
import tempfile
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get('FAN_COMIC_ROOT', str(HERE.parent))).resolve()
COMIC = ROOT
VOL = pathlib.Path(os.environ.get('COMIC_VOLUME_DIR', str(ROOT / 'volumes'))).resolve()  # 各卷目录 = VOL / vol_folder / chapter_folder
TOOLS = HERE
WORK = pathlib.Path(os.environ.get('COMIC_RUN_DIR', str(ROOT / 'build' / 'run'))).resolve()
STORY = pathlib.Path(os.environ.get('COMIC_STORY_DIR', str(VOL / 'story'))).resolve()
CATALOG_PATH = pathlib.Path(os.environ.get('COMIC_CATALOG', str(VOL / 'catalog.json'))).resolve()
FONT = os.environ.get('COMIC_FONT', '/System/Library/Fonts/Hiragino Sans GB.ttc')
W, H = 1088, 1536
STORY_PAGES = 9  # 每回正文页数（P01–P09；加扉页后 CxC 每话共 10 页）
DEFAULTS = {"size": 26, "min_size": 20, "line_gap": 1.36, "padding": 0.78,
            "max_text_width": 230, "width": 3}


def load_lettering():
    p = TOOLS / 'comic_lettering.py'
    spec = importlib.util.spec_from_file_location("yemo_lettering", str(p))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.L


L = load_lettering()

STYLE = ("Chinese historical manhua comic, new-Guofeng ink-line style set in the Three Kingdoms era of ancient China: "
         "fine black ink linework with brush-like varied lineweight, muted cel shading with painterly texture, realistic "
         "6.5-head proportions, cinematic composition. Color palette: cold desaturated blue-grey and slate tones, with "
         "warm amber firelight and torchlight accents; restrained red accents only for banners, seals and blood. "
         "Textured paper-grain feel. High detail, no chibi.")

TEXT_RULE = ("TEXT RULE: Absolutely no text or glyphs anywhere in the artwork: no letters, no writing, no Chinese "
             "characters, no inscriptions or engravings on weapons, armor or walls, no calligraphy on banners or flags "
             "(every banner and flag is plain solid cloth), no speech balloons, no captions, no blank white frames, no "
             "sound effects, no watermark, no signature, no page border. Leave clean low-detail empty areas where "
             "captions and speech balloons will be placed later: {leave}. Keep faces and key actions unobstructed.")

CATALOG = json.loads(CATALOG_PATH.read_text(encoding='utf-8'))
CAT_BY_NO = {c['no']: c for c in CATALOG}
VOL_TITLE = {1: '龙起荆襄', 2: '长安风云', 3: '洛阳决战', 4: '一统山河'}
VOL_DIRS = {v: CATALOG[(v - 1) * 15]['vol_folder'] for v in (1, 2, 3, 4)}
VOL_EN = {
    1: 'THE DRAGON RISES IN JINGXIANG',
    2: "STORMS OVER CHANG'AN",
    3: 'THE DECISIVE BATTLE OF LUOYANG',
    4: 'ONE REALM UNDER HEAVEN',
}
VOL_ROMAN = {1: 'I', 2: 'II', 3: 'III', 4: 'IV'}
BOOK = '反三国志'
AUTHOR = '周大荒'

# 保护词：自动折行时不拆开这些词
PROTECT_WORDS = [
    '刘玄德', '刘备', '玄德', '关云长', '关羽', '云长', '张翼德', '张飞', '翼德', '赵子龙', '赵云', '子龙',
    '诸葛亮', '孔明', '徐元直', '徐庶', '元直', '单福', '庞士元', '庞统', '士元', '司马徽', '水镜先生', '曹操',
    '曹孟德', '孟德', '阿瞒', '孙权', '孙仲谋', '仲谋', '周瑜', '周公瑾', '公瑾', '鲁肃', '吕蒙', '吕子明',
    '子明', '马超', '马孟起', '孟起', '马腾', '马岱', '韩遂', '黄忠', '黄汉升', '汉升', '魏延', '魏文长',
    '文长', '姜维', '姜伯约', '伯约', '孙夫人', '伏皇后', '汉献帝', '献帝', '建安皇帝', '曹丕', '曹子桓', '子桓',
    '曹植', '曹子建', '子建', '曹彰', '张松', '张永年', '永年', '太史慈', '甘宁', '甘兴霸', '兴霸', '乐进',
    '张辽', '张文远', '文远', '许褚', '徐晃', '张郃', '夏侯渊', '司马懿', '司马仲达', '仲达', '庞德', '张绣',
    '贾诩', '程昱', '荀攸', '刘表', '刘景升', '刘璋', '张任', '严颜', '法正', '刘晔', '蔡瑁', '文聘',
    '李典', '于禁', '曹仁', '曹洪', '夏侯惇', '夏侯霸', '许盛', '徐盛', '丁奉', '黄盖', '韩当', '周泰',
    '管宁', '管幼安', '幼安', '左慈', '于吉', '吉平', '董承', '伏完', '穆顺', '郗虑', '华歆', '王粲',
    '陈群', '司马朗', '刘琮', '刘琦', '蔡夫人', '蒯越', '伊籍', '孙乾', '简雍', '糜竺', '糜芳', '关平',
    '周仓', '马良', '马谡', '向朗', '向宠', '张嶷', '张翼', '张鲁', '张卫', '杨松', '杨昂', '阎圃',
    '庞羲', '孟达', '刘封', '吴懿', '吴兰', '雷铜', '魏续', '侯选', '程银', '李堪', '张横', '梁兴',
    '成宜', '马玩', '杨秋', '阎行', '韦康', '杨阜', '姜叙', '马遵', '梁绪', '钟繇', '钟会', '邓艾',
    '陈泰', '郭淮', '孙礼', '王双', '诸葛诞', '满宠', '满伯宁', '文鸯', '文钦', '文虎', '张虎', '乐綝',
    '州泰', '王昶', '王基', '石苞', '羊祜', '杜预', '陆逊', '陆抗', '朱然', '朱桓', '全琮', '诸葛恪',
    '虞翻', '蒋琬', '蒋公琰', '公琰', '费祎', '董允', '郭攸之', '张裔', '杨洪', '黄权', '李严', '李丰',
    '刘巴', '秦宓', '谯周', '杜琼', '许靖', '射援', '赖恭', '吴班', '高翔', '陈式', '吴质', '桓阶',
    '刘放', '孙资', '辛毗', '杨修', '祢衡', '孔融', '杨彪', '赵彦', '王子服', '种辑', '吴硕', '车胄',
    '刘岱', '王忠', '高览', '审配', '郭图', '袁绍', '袁术', '袁谭', '袁尚', '袁熙', '吕布', '吕奉先',
    '张济', '胡车儿', '典韦', '曹安民', '夏侯恩', '公孙渊', '公孙度', '公孙康', '程普', '孙翊', '孙静', '孙瑜',
    '孙皎', '孙奂', '孙峻', '孙綝', '孙休', '孙皓', '刘禅', '刘阿斗', '阿斗', '刘谌', '刘璿', '刘瑶',
    '甘夫人', '糜夫人', '吴国太', '乔国老', '大乔', '小乔', '黄月英', '黄承彦', '庞德公', '徐母', '太夫人', '马云騄',
    '马休', '马铁', '孟获', '祝融', '木鹿大王', '朵思大王', '吕凯', '王伉', '雍闿', '朱褒', '高定', '鄂焕',
    '曹真', '曹休', '曹爽', '曹髦', '曹奂', '曹宇', '曹峻', '曹彪', '曹干', '曹整', '曹均', '曹徽',
    '曹茂', '诸葛瞻', '诸葛尚', '诸葛乔', '诸葛果', '司马昭', '司马师', '司马炎', '司马孚', '司马望', '张春华', '张宝',
    '张角', '张梁', '左丰', '封谞', '徐奉', '蹇硕', '张让', '赵忠', '段珪', '郭胜', '毕岚', '反三国志',
    '反三国演义', '三国志', '三国演义', '汉室', '大汉', '大魏', '蜀汉', '西蜀', '东吴', '曹魏', '新野', '许昌',
    '许都', '荆州', '襄阳', '江夏', '江陵', '赤壁', '铜雀台', '潼关', '长安', '成都', '汉中', '益州',
    '凉州', '西凉', '武威', '天水', '汧阳', '扶风', '白水关', '巴州', '阆中', '绵竹', '雒城', '涪水关',
    '临潼', '渭水', '合肥', '濡须', '建业', '鄱阳', '柴桑', '夏口', '巴丘', '江油', '葭萌关', '剑阁',
    '梓潼', '定军山', '阳平关', '卧龙冈', '隆中', '水镜庄', '长秋镇', '叶县', '襄城', '八里桥', '洛阳', '孟津',
    '函谷关', '渑池', '偃师', '新安', '漳河', '延津', '濮阳', '东阿', '馆陶', '曹州', '青州', '冀州',
    '幽州', '并州', '豫州', '徐州', '扬州', '交州', '闽瓯', '柳城', '楼桑村', '九里关', '郏鄏', '方城',
    '叶城', '新蔡', '临颍', '原武', '荥泽', '上党', '安阳', '邢台', '章丘', '封邱', '九江口', '采石矶',
    '白门', '黄海', '辽东', '朝鲜', '乐浪', '带方', '桂阳', '零陵', '长沙', '武陵', '大凉山', '三连海',
    '交趾', '番禺', '南海', '苍梧', '郁林', '合浦', '九真', '日南', '象林', '滇池', '永昌', '建宁',
    '五丈原', '祁山', '陈仓', '街亭', '箕谷', '斜谷', '子午谷', '壶口', '少室', '龙门', '伊阙', '偃洛',
    '洛水', '伊水', '将军', '军师', '丞相', '都督', '主公', '使君', '皇叔', '陛下', '殿下', '大王',
    '天子', '大将军', '大司马', '太守', '刺史', '州牧', '别驾', '从事', '司马', '参军', '校尉', '都尉',
    '先锋', '元帅', '粮草', '锦马超', '青釭剑', '倚天剑', '青龙偃月刀', '丈八蛇矛', '方天画戟', '传国玺', '传国玉玺', '密诏',
    '血诏', '衣带诏', '美人计', '苦肉计', '连环计', '借刀杀人', '声东击西', '调虎离山', '围魏救赵', '十面埋伏', '八门金锁阵', '汉寿亭侯',
    '汉中王', '魏王', '魏公', '吴侯', '益州牧', '荆州牧', '冀州牧', '军师将军', '天下', '中原', '江东', '河北',
    '关中', '西川', '东川', '汉水', '长江', '黄河', '涪江', '岷江', '嘉陵江', '水镜',
]
_PROTECT_RE = re.compile("|".join(sorted((re.escape(w) for w in PROTECT_WORDS), key=len, reverse=True)))

SLOT_ROWS = {"top": 18, "upper": 300, "mid": 600, "lower": 900}


def slot_xy(slot, w, h):
    slot = slot or 'top-left'
    parts = slot.split('-')
    if len(parts) == 2:
        row, side = parts
    elif slot in SLOT_ROWS or slot == 'bottom':
        row, side = slot, 'left'
    else:
        row, side = 'top', 'left'
    if row == 'bottom':
        y = H - 22 - h
    else:
        y = SLOT_ROWS.get(row, 18)
    x = 24 if side == 'left' else W - 24 - w
    return int(x), int(y)


def tokenize_cn(line):
    out = []
    i = 0
    while i < len(line):
        m = _PROTECT_RE.match(line, i)
        if m:
            out.append(m.group(0))
            i = m.end()
        else:
            out.append(line[i])
            i += 1
    return out


def wrap_cn(line, font, avail):
    tokens = tokenize_cn(line)
    lines, cur = [], ""
    for tok in tokens:
        trial = cur + tok
        if not cur or L.char_width(font, trial) <= avail:
            cur = trial
            continue
        # 避头点：行首不放标点
        if tok[0] in L.NO_LINE_START and L.char_width(font, trial) <= avail * 1.18:
            cur = trial
            continue
        # 避尾点
        if cur and cur[-1] in L.NO_LINE_END:
            moved = cur[-1]
            cur = cur[:-1]
            lines.append(cur)
            cur = moved + tok
        else:
            lines.append(cur)
            cur = tok
    if cur:
        lines.append(cur)
    return lines or [""]


def normalize_text(text, size, max_w):
    pad = int(size * 0.78)
    avail = max(1, max_w - 2 * pad)
    font = L.load_font(FONT, size)
    out = []
    for raw in str(text).replace('\\n', '\n').split('\n'):
        raw = raw.strip()
        if not raw:
            continue
        out.extend(wrap_cn(raw, font, avail))
    return '\n'.join(out)


def bubble_style_defaults(style):
    if style == 'caption':
        return 21, 260
    if style == 'shout':
        return 30, 180
    return 26, 170


def make_spec(chapter, page):
    spec = {"page": {"w": W, "h": H}, "font": FONT, "defaults": dict(DEFAULTS),
            "keepout": [], "bubbles": []}
    for b in page.get('bubbles', []):
        # bare_box：模型已画出气泡实体，只用 bare（裸字）把台词排进该气泡框
        if b.get('bare_box'):
            fx, fy, fw, fh = [float(v) for v in b['bare_box']]
            bx, by = int(round(fx * W)), int(round(fy * H))
            bw, bh = int(round(fw * W)), int(round(fh * H))
            raw = str(b['text']).replace('\\n', '\n').strip()
            size0 = int(b.get('size') or 26)
            fit = None
            for sz in range(size0, 19, -1):
                font = L.load_font(FONT, sz)
                lines_fit = []
                for raw_ln in raw.split('\n'):
                    lines_fit.extend(wrap_cn(raw_ln, font, int(bw * 0.84)))
                widest = max((L.char_width(font, ln) for ln in lines_fit), default=0)
                lh = int(sz * DEFAULTS['line_gap'])
                if widest <= bw * 0.86 and len(lines_fit) * lh <= bh * 0.80:
                    fit = (sz, lines_fit, lh)
                    break
            if fit is None:
                sz = DEFAULTS['min_size']
                font = L.load_font(FONT, sz)
                lines_fit = []
                for raw_ln in raw.split('\n'):
                    lines_fit.extend(wrap_cn(raw_ln, font, int(bw * 0.84)))
                fit = (sz, lines_fit, int(sz * DEFAULTS['line_gap']))
            sz, lines_fit, lh = fit
            entry = {"speaker": b.get('speaker', ''), "text": "\n".join(lines_fit), "style": "bare",
                     "size": sz, "max_w": int(bw * 0.86), "x": bx, "y": by, "w": bw, "h": bh,
                     "align": "center"}
            entry['_slot'] = 'bare-box'
            entry['_bw'], entry['_bh'] = bw, bh
            spec['bubbles'].append(entry)
            continue
        style = b.get('style', 'round')
        d_size, d_maxw = bubble_style_defaults(style)
        size = int(b.get('size') or d_size)
        max_w = int(b.get('max_w') or d_maxw)
        text = normalize_text(b['text'], size, max_w)
        bw, bh, font, lines, line_h, used = L.measure_box(
            text, FONT, DEFAULTS['padding'], size, DEFAULTS['min_size'],
            DEFAULTS['line_gap'], max_w, style)
        if b.get('box'):  # 显式外框（0-1 分数 [fx,fy,fw,fh]），用于精修个别气泡
            fx, fy, fw, fh = [float(v) for v in b['box']]
            x, y = int(round(fx * W)), int(round(fy * H))
            bw, bh = int(round(fw * W)), int(round(fh * H))
            slot = b.get('slot', 'custom')
        elif b.get('xy'):  # 显式左上角（0-1 分数 [fx,fy]），尺寸仍按文字自动算
            fx, fy = [float(v) for v in b['xy']]
            x, y = int(round(fx * W)), int(round(fy * H))
            slot = b.get('slot', 'custom')
        else:
            slot = b.get('slot', 'top-left')
            x, y = slot_xy(slot, bw, bh)
        entry = {"speaker": b.get('speaker', ''), "text": text, "style": style,
                 "size": size, "max_w": max_w, "x": x, "y": y}
        if b.get('box'):
            entry['w'], entry['h'] = bw, bh
        if b.get('box') or b.get('xy'):
            entry['_fixed'] = True
        if style in ('caption', 'bare'):
            entry['align'] = b.get('align', 'left')
        if b.get('face'):
            fx, fy, fw, fh = [float(v) for v in b['face']]
            entry['face'] = [int(fx * W), int(fy * H), int(fw * W), int(fh * H)]
        tail_to = b.get('tail_to')
        if (not tail_to) and entry.get('face'):
            f = entry['face']
            tail_to = [(f[0] + f[2] / 2) / W, (f[1] + f[3] / 2) / H]
        if tail_to and style not in ('caption', 'bare'):
            entry['tail'] = {"to": [int(float(tail_to[0]) * W), int(float(tail_to[1]) * H)]}
        entry['_slot'] = slot
        entry['_bw'], entry['_bh'] = bw, bh
        # 保留 set_max_length 供特殊需要：不覆盖默认
        if b.get('tail_max_length'):
            entry.setdefault('tail', {})['max_length'] = b['tail_max_length']
        if b.get('cover'):
            entry['cover'] = b['cover']
        spec['bubbles'].append(entry)
    for k in page.get('keepout') or []:
        fx, fy, fw, fh = [float(v) for v in k]
        spec['keepout'].append([int(fx * W), int(fy * H), int(fw * W), int(fh * H)])
    return spec


def strip_internal(spec):
    s = copy.deepcopy(spec)
    for b in s['bubbles']:
        for k in [k for k in b if k.startswith('_')]:
            b.pop(k, None)
    return s


LEAVE_RE = re.compile(r"(?:^|(?<=\. ))\s*(?:Leave|Keep|Reserve)\b[^.]*\.", re.I)


def clean_desc(desc):
    """去掉旧稿里「为气泡留白」的句子，避免模型在画面上预画空白气泡/白方块。"""
    out = LEAVE_RE.sub("", desc or "")
    out = re.sub(r"\s+", " ", out).strip()
    return out


def build_prompt(chapter, page):
    parts = [page['layout_en'].strip(), "", "STYLE: " + STYLE, "",
             "SETTING: " + page['setting_en'].strip(), ""]
    for i, p in enumerate(page['panels'], 1):
        parts.append(f"PANEL {i} ({p['pos'].strip()}): {clean_desc(p['desc'])}")
        parts.append("")
    parts.append(TEXT_RULE.format(leave=page['leave'].strip()))
    return "\n".join(parts).strip() + "\n"


def _simulate_paths(tag):
    tmp = pathlib.Path(tempfile.gettempdir()) / 'fx3_sim'
    tmp.mkdir(exist_ok=True)
    return tmp, tmp / 'blank.png', tmp / f'{tag}.json', tmp / f'{tag}.png'


def simulate(spec, tag="sim", quiet=True):
    tmp, blank, spec_path, out = _simulate_paths(tag)
    if not blank.exists():
        Image.new('RGB', (W, H), (255, 255, 255)).save(blank)
    spec_path.write_text(json.dumps(strip_internal(spec), ensure_ascii=False), encoding='utf-8')
    rep = L.process(str(blank), str(spec_path), str(out))
    warns = list(rep.get('warnings') or [])
    # 额外校验：气泡之间互不重叠
    boxes = [b['box'] for b in rep['bubbles']]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            if L.overlap(boxes[i], boxes[j], pad=4):
                warns.append(f"[{i}↔{j}] 气泡互相重叠 {boxes[i]} / {boxes[j]}")
    return warns, rep


ALT_SLOTS = ["top-left", "top-right", "upper-left", "upper-right",
             "mid-left", "mid-right", "lower-left", "lower-right",
             "bottom-left", "bottom-right"]


def optimize_spec(spec, tag, max_passes=2):
    """若模拟有警告，逐气泡尝试换槽位以消除警告；返回 (spec, warnings)。"""
    warns, rep = simulate(spec, tag)
    if not warns:
        return spec, []
    for _ in range(max_passes):
        improved = False
        for i in range(len(spec['bubbles'])):
            if (spec['bubbles'][i].get('w') and spec['bubbles'][i].get('h')) or spec['bubbles'][i].get('_fixed'):
                continue  # bare_box / 显式定位固定框，不参与换槽位
            cur_slot = spec['bubbles'][i].get('_slot')
            best_warns = warns
            best_spec = None
            for s in ALT_SLOTS:
                if s == cur_slot:
                    continue
                trial = copy.deepcopy(spec)
                b = trial['bubbles'][i]
                x, y = slot_xy(s, b['_bw'], b['_bh'])
                b['x'], b['y'], b['_slot'] = x, y, s
                w, _ = simulate(trial, tag + '_o')
                if len(w) < len(best_warns):
                    best_warns, best_spec = w, trial
            if best_spec is not None:
                spec, warns = best_spec, best_warns
                improved = True
                if not warns:
                    return spec, []
        if not improved:
            break
    return spec, warns


# ---------------- 结构校验 ----------------

CN_RE = re.compile(r'[\u4e00-\u9fff]')
BANNED_STYLE_RE = re.compile(r'Japanese|anime|\bmanga\b|screentone|halftone|speed ?lines|impact (?:frame|shading)|'
                             r'glossy|vivid|spiky hair|large expressive eyes|exaggerated (?:manga )?expression|'
                             r'cel[- ]shaded|cel shading|saturated colors', re.I)

ANCHORS = {
    'Liu Bei': "Liu Bei, a benevolent Han warlord in his forties with a long refined face, gentle yet resolute eyes, a thin mustache and short beard, wearing a dark teal Han lord's robe with subtle cloud patterns and a tall black headcloth",
    'Guan Yu': 'Guan Yu, a towering warrior with a ruddy red face, long flowing black beard reaching his chest, phoenix eyes and thick slanted brows, wearing dark green Han armor and a green headscarf, wielding the great Green Dragon crescent blade',
    'Zhang Fei': 'Zhang Fei, a fierce burly warrior with a dark tanned face, round glaring eyes, a bristling black beard and wild hair bound by a dark iron headband, wearing dark iron armor over black robes, wielding a long serpent halberd',
    'Zhao Yun': 'Zhao Yun, a handsome young general in his twenties with a clean noble face, sharp bright eyes, sword-like eyebrows and black hair in a high topknot with a silver headpiece, wearing bright silver-white Han lamellar armor and a white cloak, wielding a long silver-tipped spear',
    'Zhuge Liang': "Zhuge Liang, a slender strategist in his late twenties with a refined pale face, calm deep eyes, a thin mustache and a short chin beard, wearing a white crane-feather robe with a dark border and a tall black scholar's cap with two trailing ribbons, holding a white feather fan",
    'Xu Shu': "Xu Shu, a lean scholar-strategist in his thirties with a clear earnest face, lively intelligent eyes and a short neat beard, wearing a plain slate-blue scholar's robe and a black cloth cap, a long sword at his waist",
    'Pang Tong': "Pang Tong, a short stocky strategist in his thirties with a broad homely face, bright shrewd eyes and a sparse beard, wearing a loose dark purple-brown scholar's robe and a black cap",
    'Sima Hui': 'Sima Hui, a serene old hermit scholar in his sixties with a long white beard, kind knowing eyes and a white cloth cap, wearing a loose pale grey robe',
    'Cao Cao': "Cao Cao, a commanding warlord in his late forties with a sharp dark face, narrow piercing eyes, thick brows and a full black beard streaked with grey, wearing an ornate black-and-gold lord's robe over armor and a tall dark crown, carrying a straight sword",
    'Sun Quan': "Sun Quan, a young Wu lord in his late twenties with a square handsome face, a short dark beard and bright ambitious eyes, wearing a dark red Wu lord's robe with a jade belt and a black headdress, carrying a sword",
    'Zhou Yu': 'Zhou Yu, a strikingly handsome Wu commander in his late twenties with a fair refined face, fine sharp eyes and long dark hair under a silver headpiece, wearing silver scale armor over a white-and-red robe, a red cloak on his shoulders, wielding a long sword',
    'Ma Chao': 'Ma Chao, a proud young warrior in his twenties with a noble angular face, fierce bright eyes and long dark hair under a lion-shaped silver helmet with a white plume, wearing gleaming silver-white armor with a white lion cloak, wielding a long silver spear',
    'Ma Teng': 'Ma Teng, a veteran Xiliang general in his fifties with a weathered hawk-like face, a grey beard and a fur-trimmed helmet, wearing dark silver armor and a fur-edged cloak',
    'Ma Dai': 'Ma Dai, a sturdy young Xiliang cavalry officer in his twenties with a square sun-browned face, bold eyes and a clean-shaven jaw, wearing a fur-trimmed silver helmet, dark lamellar armor and a wolf-fur cloak, wielding a long sabre',
    'Huang Zhong': 'Huang Zhong, a white-haired veteran archer-general in his sixties with a strong tanned face, white beard and brows, and keen eyes, wearing dark iron armor over an old red coat and a red-plumed helmet, wielding a heavy bow and a broad sabre',
    'Wei Yan': 'Wei Yan, a burly impassioned general in his thirties with a broad face, sharp bold eyes and a thick black beard, bare-headed with black hair in a topknot, wearing dark iron armor and a crimson cloak, wielding a long sabre',
    'Jiang Wei': 'Jiang Wei, a youthful clever officer in his early twenties with a bright handsome face, clear quick eyes and black hair in a topknot, wearing light silver armor over a blue robe, wielding a spear',
    'Lady Sun': 'Lady Sun, a proud beautiful young woman in her twenties with a sharp elegant face, fierce eyes and black hair in a high bun with a gold phoenix pin, wearing a red-and-white riding dress with a short cloak, carrying a sword',
    'Empress Fu': 'Empress Fu, a fragile dignified empress in her twenties with a pale oval face, sorrowful eyes and black hair in an elaborate court coiffure with golden pins, wearing a deep crimson imperial robe with phoenix embroidery',
    'Emperor Xian': 'Emperor Xian of Han, a thin pale young emperor in his twenties with a weak gentle face, anxious eyes and a slim mustache, wearing a dark crimson-and-black imperial dragon robe and a tall flat-topped imperial crown with tassels',
    'Cao Pi': 'Cao Pi, a narrow-faced prince in his thirties with cold calculating eyes, a thin mustache and neatly bound black hair, wearing a dark purple-black princely robe and a tall black crown',
    'Cao Zhi': 'Cao Zhi, a poetic young prince in his twenties with a pale sensitive face, expressive melancholy eyes and loose black hair under a silver crown, wearing a flowing white-and-blue princely robe',
    'Zhang Song': "Zhang Song, a short homely official in his forties with a broad flat face, bright shrewd eyes and a sparse mustache, wearing a plain brown official's robe and a black cap",
    'Taishi Ci': 'Taishi Ci, a vigorous Wu general in his thirties with a bold handsome face, thick brows and a short dark beard, wearing dark red-brown armor and a steel helmet, wielding a halberd',
    'Gan Ning': 'Gan Ning, a wild fearless Wu naval warrior in his thirties with a dark tanned face, fierce eyes and a bristling beard, wearing sleeveless dark leather-and-iron armor with a red sash and a bandanna, wielding a long sabre and carrying a bow',
    'Zhang Liao': 'Zhang Liao, a disciplined Wei general in his thirties with a stern square face, cool steady eyes and a short beard, wearing dark lamellar armor and a steel helmet with a red tassel, wielding a halberd',
    'Xu Chu': 'Xu Chu, a gigantic Wei warrior with a broad brutal face, glaring eyes and a bushy black beard, wearing heavy black iron armor and a spiked helmet, wielding a massive broad sabre',
    'Xu Huang': 'Xu Huang, a veteran Wei general in his forties with a lean weathered face, sharp eyes and a short beard, wearing dark iron armor and a steel helmet, wielding a long axe',
    'Zhang He': 'Zhang He, a proud Wei general in his thirties with a handsome sharp face and a neat mustache, wearing ornate silver-and-black armor and a white-plumed helmet, wielding a long spear',
    'Xiahou Yuan': 'Xiahou Yuan, an aggressive Wei general in his forties with a square bearded face, bold eyes and a steel helmet, wearing dark heavy armor and a dark red cloak, wielding a long spear and bow',
    'Sima Yi': 'Sima Yi, a sinister strategist-general in his thirties with a pale narrow face, hooded hawk eyes and a thin mustache, wearing a black robe over dark armor and a tall black cap',
    'Pang De': 'Pang De, a brave Xiliang-born Wei general in his thirties with a stern tanned face and a short beard, wearing dark iron armor and a white-plumed helmet, wielding a great sabre',
    'Zhang Xiu': 'Zhang Xiu, a lean Xiliang general in his thirties with a sharp wary face, narrow eyes and a short beard, wearing dark lamellar armor and a steel helmet, wielding a spear',
    'Jia Xu': "Jia Xu, a thin cunning strategist in his forties with a narrow calm face, sly eyes and a thin mustache, wearing a dark grey official's robe and a tall black cap",
    'Cheng Yu': "Cheng Yu, a severe Wei strategist in his fifties with a long stern face, cold eyes and a long thin beard, wearing a dark blue official's robe and a black cap",
    'Liu Biao': "Liu Biao, a dignified aging Han governor in his fifties with a refined face and long grey beard, wearing a dark blue-and-gold governor's robe and a tall black cap",
    'Liu Zhang': "Liu Zhang, a weak plump Han governor in his forties with a soft pale face, timid eyes and a short mustache, wearing a luxurious pale gold governor's robe and a black crown",
    'Zhang Ren': 'Zhang Ren, a loyal Shu general in his forties with a resolute face, sharp eyes and a short beard, wearing dark red Shu armor and a steel helmet, wielding a long spear',
    'Yan Yan': 'Yan Yan, an old Shu general in his sixties with a white beard and a scarred weathered face, wearing old bronze armor and a helmet, wielding a big sabre',
    'Fa Zheng': "Fa Zheng, a shrewd Shu advisor in his thirties with a thin sharp face, narrow eyes and a short mustache, wearing a dark green scholar's robe and a black cap",
    'Lu Su': 'Lu Su, a steady Wu statesman-general in his thirties with a broad honest face, calm eyes and a short beard, wearing a dark teal robe over light armor and a black cap',
    'Lu Meng': 'Lu Meng, a lean Wu commander in his thirties with a sharp tanned face, wolf-like eyes and a short beard, wearing dark Wu armor and a plain leather helmet, wielding a long sabre',
    'Huang Gai': 'Huang Gai, a veteran Wu general in his fifties with a weathered face, white-streaked beard and fierce eyes, wearing old iron armor and a red cloak',
    'Liu Ye': "Liu Ye, a clever Wei court advisor in his thirties with a refined narrow face, quick eyes and a neat mustache, wearing a dark plum official's robe and a black cap",
    'Han Sui': 'Han Sui, a wily Xiliang warlord in his fifties with a thin weathered face, narrow eyes and a grey beard, wearing dark fur-trimmed armor and a fur cap',
    'Xu Sheng': 'Xu Sheng, a bold Wu general in his thirties with a square face and a short beard, wearing dark red armor and a steel helmet, wielding a halberd',
    'Zhou Cang': "Zhou Cang, a burly loyal guard with a dark face and bristling beard, wearing a green tunic and a headband, carrying Guan Yu's great blade",
    'Liu Qi': 'Liu Qi, a gentle young Han nobleman in his twenties with a pale refined face, wearing a pale blue robe and a black cap',
    'Liu Cong': 'Liu Cong, a weak young Han nobleman in his teens with a soft pale face, wearing a richly embroidered pale gold robe and a small crown',
    'Cai Mao': 'Cai Mao, a sleek Wu naval commander in his forties with a smooth face, narrow eyes and a neat mustache, wearing dark blue naval armor over a red robe',
    'Wen Pin': 'Wen Pin, a stern Wei general in his thirties with a square face, calm eyes and a short beard, wearing dark grey armor and a steel helmet',
    'Li Dian': 'Li Dian, a cautious Wei general in his thirties with a round face and short beard, wearing dark armor and a steel helmet, wielding a spear',
    'Yu Jin': 'Yu Jin, a strict Wei general in his forties with a long stern face and thin beard, wearing dark iron armor and a steel helmet',
    'Cao Ren': 'Cao Ren, a stout Wei commander in his forties with a broad face, heavy brows and a thick beard, wearing heavy dark armor and a red cloak',
    'Cao Hong': 'Cao Hong, a hot-tempered Wei general in his forties with a broad dark face and bristling beard, wearing dark red armor and a steel helmet, wielding a sabre',
    'Xiahou Dun': 'Xiahou Dun, a one-eyed Wei general in his forties with a scarred face and an eyepatch over his left eye, wearing dark heavy armor and a steel helmet, wielding a long spear',
    "Xu Shu's mother": "Xu Shu's mother, a dignified old woman in her sixties with silver hair in a neat bun, a lined kind face and clear stern eyes, wearing a plain dark blue widow's robe",
    'Hua Xin': "Hua Xin, a sleek Wei court minister in his fifties with a smooth pale face, narrow eyes, a thin mustache and a short grey goatee, wearing a dark purple official's robe and a tall black cap",
    'Xi Lü': "Xi Lü, a nervous Wei court minister in his forties with a thin face and a short beard, wearing a dark red official's robe and a black cap",
    'Empress Cao': 'Empress Cao, a calm dignified young empress in her twenties with a composed oval face and black hair in a court coiffure, wearing a dark blue-and-gold imperial robe',
    'Guo Jia': "Guo Jia, a frail brilliant Wei strategist in his twenties with a pale thin face, bright eyes and loose dark hair, wearing a light grey scholar's robe",
    'Xu You': "Xu You, a proud restless Wei advisor in his thirties with a long face, sharp eyes and a thin mustache, wearing a brown official's robe and a black cap",
    'Wu Yi': 'Wu Yi, a Shu general in his forties with a broad dignified face and short beard, wearing dark red armor and a steel helmet',
    'Cao Zhang': 'Cao Zhang, a burly yellow-bearded Wei prince-general in his thirties with a square determined face and bold eyes, wearing bright silver-and-gold armor and a white-plumed helmet, wielding a long spear',
    'Zhuge Zhan': 'Zhuge Zhan, a fair-faced young Shu officer with a refined face, clear bright eyes and black hair in a neat topknot with a small silver crown, wearing light silver armor over a pale blue robe, wielding a short spear',
    'Lu Xun': "Lu Xun, a calm young Wu marshal in his thirties with a narrow refined face, clear steady eyes, a clean-shaven face and black hair under a small black cap, wearing a dark blue commander's robe over light armor",
    'Wen Yang': 'Wen Yang, a lean bold young Shu officer in his twenties with a sharp handsome face, bright intense eyes, a clean-shaven face and black hair in a topknot, wearing dark iron armor and a red-trimmed helmet, wielding a long spear and carrying a bow',
    'Xiang Chong': 'Xiang Chong, a steady young Shu general in his thirties with a square clean-shaven face and calm eyes, wearing dark red-brown armor and a steel helmet, wielding a halberd',
    'Ma Su': "Ma Su, a clever young Shu advisor in his thirties with a clear fair face, bright quick eyes, a clean-shaven face and black hair in a topknot with a black cap, wearing a dark blue scholar's robe",
    'Deng Ai': 'Deng Ai, a gaunt sharp-eyed Wei general in his forties with a thin weathered face, a thin mustache and a short goatee, wearing dark lamellar armor and a black cap, wielding a long sabre',
    'Wang Ping': 'Wang Ping, a steady Shu general in his thirties with a square sun-browned face and a short beard, wearing dark iron armor and a plain steel helmet, wielding a long sabre',
    'Li Yan': 'Li Yan, a stern Shu general in his forties with a square jaw, heavy brows and a neat short beard, wearing dark iron armor and a plain steel helmet, wielding a great sabre',
    'Ma Yunlu': 'Ma Yunlu, a fierce young woman general in her twenties with a bright bold face, sharp brave eyes and black hair tied in a high ponytail, wearing silver-white riding armor with a red sash, wielding a long silver spear',
    'Zhang Zhao': 'Zhang Zhao, a grave old Wu elder statesman in his sixties with white hair, white brows and a long white beard, wearing a dark purple official\'s robe and a tall black cap',
    'Han Dang': 'Han Dang, a lean veteran Wu general in his fifties with a weathered long face, a grey-streaked beard and stern eyes, wearing dark red-brown armor and a steel helmet, wielding a long sabre',
    'Yu Si': 'Yu Si, a lean young Yue commander in his twenties with a narrow clever face, calm eyes, a clean-shaven face and black hair in a topknot, wearing dark red armor and a leather helmet, wielding a long spear',
    'Zhang Hong': "Zhang Hong, a white-haired Wu envoy-scholar in his fifties with a smooth, freshly shaven face, his cheeks, chin and upper lip completely bare, and a mild shrewd face, wearing a dark teal official's robe and a tall black cap",
    'Zhang Bao': 'Zhang Bao, a vigorous young Shu general in his twenties with a bold handsome face, thick dark brows, bright eyes and a clean-shaven face, wearing silver-white armor and a silver helmet with a white plume, wielding a long serpent halberd',
    'Xin Pi': 'Xin Pi, a lean middle-aged Wei civil official in his forties with a narrow scholarly face, cautious eyes and a short goatee, wearing a dark official\'s robe and a tall black cap',
    'Mu Shun': 'Mu Shun, a lean middle-aged Han palace eunuch with a lined earnest face, quick wary eyes and a short mustache',
    'Pan Zhang': 'Pan Zhang, a lean bold Wu officer in his thirties with a sharp face and bright steady eyes, wearing a plain white robe, wielding a short blade',
    'Gongsun Yuan': 'Gongsun Yuan, a sleek middle-aged Liaodong lord in his forties with a narrow watchful face and a thin mustache, wearing a dark green-and-gold robe and a tall black cap',
}


def validate_story(data, simulate_geometry=True, optimize=False):
    """返回 (errors, warnings)。errors 非空即不合规。"""
    errors, warnings = [], []
    if not isinstance(data, dict):
        return ["顶层必须是 JSON 对象"], []
    for k in ("no", "folder", "title", "pages"):
        if k not in data:
            errors.append(f"缺少顶层字段 {k}")
    pages = data.get("pages") or []
    if len(pages) != STORY_PAGES:
        errors.append(f"pages 必须 {STORY_PAGES} 页（P01-P{STORY_PAGES:02d}），当前 {len(pages)}")
    expected_pages = [f"P{i:02d}" for i in range(1, STORY_PAGES + 1)]
    for idx, page in enumerate(pages):
        tag = f"P{idx+1:02d}"
        if idx < STORY_PAGES and page.get("page") != expected_pages[idx]:
            warnings.append(f"{tag}: page 字段建议为 {expected_pages[idx]}")
        for k in ("layout_en", "setting_en", "panels", "leave", "bubbles"):
            if not page.get(k):
                errors.append(f"{tag}: 缺少 {k}")
        for k in ("layout_en", "setting_en", "leave"):
            val = str(page.get(k, ""))
            if CN_RE.search(val):
                errors.append(f"{tag}: {k} 含中文字符（提示词必须全英文）")
            if len(val) < 12:
                errors.append(f"{tag}: {k} 太短")
        panels = page.get("panels") or []
        if len(panels) not in (3, 4):
            errors.append(f"{tag}: panels 必须 3 或 4 格，当前 {len(panels)}")
        full_desc = ""
        for pi, p in enumerate(panels, 1):
            pos, desc = str(p.get("pos", "")), str(p.get("desc", ""))
            if not pos or not desc:
                errors.append(f"{tag}: 第 {pi} 格缺 pos/desc")
                continue
            if CN_RE.search(pos) or CN_RE.search(desc):
                errors.append(f"{tag}: 第 {pi} 格含中文字符")
            if len(desc) < 160:
                errors.append(f"{tag}: 第 {pi} 格 desc 太短（{len(desc)} 字符，需 ≥160）")
            if len(desc) > 1600:
                warnings.append(f"{tag}: 第 {pi} 格 desc 偏长（{len(desc)} 字符）")
            full_desc += " " + desc
        for name, anchor in ANCHORS.items():
            if name in full_desc and anchor not in full_desc:
                errors.append(f"{tag}: 出现 {name} 但未逐字复制英文锚定句：{anchor[:60]}…")
        low = full_desc.lower()
        if ("banner" in low or "flag" in low) and ("plain solid" not in low and "empty cloth" not in low and "no characters" not in low and "no writing" not in low):
            warnings.append(f"{tag}: 提到旗帜但未写“纯色无字”")
        style_blob = " ".join([str(page.get("layout_en", "")), str(page.get("setting_en", "")),
                               str(page.get("leave", "")), full_desc])
        m_ban = BANNED_STYLE_RE.search(style_blob)
        if m_ban:
            warnings.append(f"{tag}: 出现日漫/高饱和画风词「{m_ban.group(0)}」（新国风不用）")
        bubbles = page.get("bubbles") or []
        if not (1 <= len(bubbles) <= 5):
            errors.append(f"{tag}: bubbles 数量应为 1-5，当前 {len(bubbles)}")
        elif not (3 <= len(bubbles) <= 4):
            warnings.append(f"{tag}: bubbles 建议 3-4 个，当前 {len(bubbles)}")
        n_cap = sum(1 for b in bubbles if b.get("style", "round") == "caption")
        if bubbles and n_cap != 1:
            warnings.append(f"{tag}: 建议恰好 1 个 caption（当前 {n_cap}）")
        for bi, b in enumerate(bubbles, 1):
            style = b.get("style", "round")
            if style not in ("caption", "round", "oval", "thought", "shout", "bare"):
                errors.append(f"{tag}: 气泡 {bi} style 非法 {style}")
            if not str(b.get("speaker", "")).strip():
                errors.append(f"{tag}: 气泡 {bi} 缺 speaker")
            text = str(b.get("text", "")).strip()
            if not text:
                errors.append(f"{tag}: 气泡 {bi} 缺 text")
            plain = text.replace("\\n", "").replace("\n", "")
            if style == "caption":
                if len(plain) > 48:
                    errors.append(f"{tag}: 气泡 {bi} 旁白过长（{len(plain)} 字，≤48）")
                if len(plain) < 6:
                    warnings.append(f"{tag}: 气泡 {bi} 旁白过短")
                if not (b.get("box") or b.get("xy")) and b.get("slot") not in ALT_SLOTS:
                    warnings.append(f"{tag}: 气泡 {bi} caption 建议给 slot（如 top-left）")
                if b.get("face"):
                    errors.append(f"{tag}: 气泡 {bi} caption 不应有 face")
            else:
                if len(plain) > 34:
                    errors.append(f"{tag}: 气泡 {bi} 对白过长（{len(plain)} 字，≤34）")
                if b.get("bare_box"):
                    bb = b["bare_box"]
                    if not (isinstance(bb, list) and len(bb) == 4 and all(0 <= float(v) <= 1 for v in bb)):
                        errors.append(f"{tag}: 气泡 {bi} bare_box 必须是 4 个 0-1 数")
                else:
                    has_box = bool(b.get("box"))
                    has_xy = bool(b.get("xy"))
                    if has_box:
                        bb = b["box"]
                        if not (isinstance(bb, list) and len(bb) == 4 and all(0 <= float(v) <= 1 for v in bb)):
                            errors.append(f"{tag}: 气泡 {bi} box 必须是 4 个 0-1 数")
                    elif has_xy:
                        xy = b["xy"]
                        if not (isinstance(xy, list) and len(xy) == 2 and all(0 <= float(v) <= 1 for v in xy)):
                            errors.append(f"{tag}: 气泡 {bi} xy 必须是 2 个 0-1 数")
                    elif b.get("slot") not in ALT_SLOTS:
                        errors.append(f"{tag}: 气泡 {bi} 缺合法 slot（{ALT_SLOTS}）")
                    if not b.get("face"):
                        warnings.append(f"{tag}: 气泡 {bi} 缺 face 分数框（[fx,fy,fw,fh]，0-1）")
                    else:
                        face = b["face"]
                        if not (isinstance(face, list) and len(face) == 4 and all(0 <= float(v) <= 1 for v in face)):
                            errors.append(f"{tag}: 气泡 {bi} face 必须是 4 个 0-1 数")
                    if b.get("tail_to"):
                        t = b["tail_to"]
                        if not (isinstance(t, list) and len(t) == 2 and all(0 <= float(v) <= 1 for v in t)):
                            errors.append(f"{tag}: 气泡 {bi} tail_to 必须是 2 个 0-1 数")
            # 显式断行提示（按实际字体宽度与 max_w 判断；bare_box 由框内自适应字号，不检查）
            if not b.get("bare_box"):
                d_size, d_maxw = bubble_style_defaults(style)
                b_size = int(b.get("size") or d_size)
                b_maxw = int(b.get("max_w") or d_maxw)
                b_avail = max(1, b_maxw - 2 * int(b_size * DEFAULTS["padding"]))
                fnt = L.load_font(FONT, b_size)
                for ln in text.replace("\\n", "\n").split("\n"):
                    if L.char_width(fnt, ln) > b_avail + 1:
                        warnings.append(f"{tag}: 气泡 {bi} 单行「{ln}」超宽（{round(L.char_width(fnt, ln))}>{b_avail}px），将被自动折行")
    # 几何模拟
    if not errors and simulate_geometry:
        for page in pages:
            tag = f"ch{data.get('no')}_{page.get('page')}"
            spec = make_spec(data, page)
            if optimize:
                spec, warns = optimize_spec(spec, tag)
            else:
                warns, _ = simulate(spec, tag)
            for w in warns:
                warnings.append(f"{tag}: {w}")
    prompt_lens = []
    if not errors:
        for page in pages:
            prompt_lens.append(len(build_prompt(data, page)))
    return errors, warnings, prompt_lens
