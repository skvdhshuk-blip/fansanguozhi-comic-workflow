# 流水线详解

《反三国志》全 4 卷 60 回 600 页（每回 1 扉页 + 9 正文）的完整生产流水线。
基于 [夜秣漫画生成器](../skills/yemo-comic-generator/) 的 **「文字模式 C · 图字分离」** 路线：模型只画无字整页，中文气泡、旁白、页脚全部由脚本精确排版叠加。

```text
原著回目（周大荒《反三国演义》，公有领域）
  → ① 设定/锚定（docs/style-guide.md、docs/characters-anchors-en.md）
  → ② 分镜 story JSON（volumes/story/chNN.json，每回 9 页）
  → ③ validate_story.py 自动校验（结构 + 提示词 + 气泡几何 + 文案行宽）
  → ④ build_pages.py 生成 prompt.txt / 气泡表.json / 分镜脚本.md
  → ⑤ strata_image.py 生图（1088×1536 无字整页，seed = 回号×100 + 页码）
  → ⑥ comic_lettering.py 叠字（无字页 + 气泡表 → 成品页 1088×1536）
  → ⑦ add_footer_fx3.py 加 46px 页脚（成品页 1088×1582）
  → ⑧ 质检（make_qc.py / scan_bubbles.py + 逐页目检 + 复核 rubric）
  → ⑨ make_pdf.py 分卷 A4 PDF（简体）
  → ⑩ build_hant_fx3.py 繁體版（OpenCC s2tw + 繁體重疊字 + 繁體頁腳 → CxC 上架素材）
```

## 0. 仓库目录约定

```text
volumes/
├── catalog.json                 # 60 回清单（no/cn/title/subtitle/full_title/folder/en/vol/vol_folder/vol_title…）
├── story/ch01.json … ch60.json  # 60 份分镜源数据（每回 9 页）
├── 第一卷-龙起荆襄/              # 4 个卷目录（第二卷-长安风云 / 第三卷-洛阳决战 / 第四卷-一统山河）
│   ├── 目检记录.md、质检汇总.md
│   └── 第一回-省诈书水镜留元直/
│       ├── 分镜脚本.md
│       └── 页-01 … 页-09/
│           ├── prompt.txt      # 整页英文生图提示词（build_pages.py 生成）
│           └── 气泡表.json      # 气泡/旁白坐标与样式规格（lettering 用）
└── （生成物：页-00-扉页/扉页.png、页-0N/无字页.png、页-0N/成品页.png、00-卷首/封面.png、目录-1.png）
```

- 仓库只跟踪文本工程文件（story JSON、prompt.txt、气泡表.json、分镜脚本.md、catalog.json、文档）；
  运行时生成的 PNG/PDF/日志由 `.gitignore` 忽略；完整繁體版上线成品（600 页 JPG + 60 张章封 + 卷封/目录 + 四卷 PDF）已归档在 `finished/繁體版/`；简体无损 PNG 成品页/无字页不入库。本地跑完整流水线后生成物落在同样的卷目录下。
- 运行态（`queue_state.json`、`queue.log`）与中间产物默认写到 `build/`（已被忽略）。
- `pipeline/common.py` 默认把仓库根当 `ROOT`、`<repo>/volumes` 当 `VOL`、`<repo>/volumes/story` 当 `STORY`，
  可用环境变量覆盖（见 §10）。

## 1. 分镜 story JSON（volumes/story/chNN.json）

顶层字段：`no`（回号）、`folder`（catalog 的章节目录名）、`title`（回目上半句）、`summary`（本回一句话）、`pages`（恰好 9 个，P01–P09）。

每页字段：

```json
{
  "page": "P01",
  "title_cn": "4–10 字小标题",
  "layout_id": "SB-004",
  "layout_name": "顶部大格开场",
  "layout_en": "版式锚定句（逐字用模板）",
  "setting_cn": "中文场次（分镜脚本用）",
  "setting_en": "25–60 词英文场次：地点、时间、光线、色调、气氛",
  "panels": [{"pos": "top, wide establishing shot", "desc": "英文画面描述，160–1600 字符"}],
  "leave": "英文：留给气泡/旁白的空位（与气泡槽位一致）",
  "bubbles": [
    {"speaker": "旁白", "style": "caption", "text": "…", "slot": "top-left", "size": 21, "max_w": 300},
    {"speaker": "程昱", "style": "round", "text": "…", "slot": "upper-right",
     "face": [0.70, 0.34, 0.09, 0.09], "tail_to": [0.745, 0.385]}
  ]
}
```

完整写作规范（剧情节奏、版式模板与槽位坐标、安全气泡组合、改写守则）见 **[story-json-guide.md](story-json-guide.md)**；画风与禁用词见 **[style-guide.md](style-guide.md)**；人物锚定句见 **[characters-anchors-en.md](characters-anchors-en.md)**（代码事实源 `pipeline/common.py: ANCHORS`，82 位）。

### 版式模板（6 套在用）

| 模板 | layout_id | 名称 | 格数 | 540 页中使用 |
|---|---|---|---|---|
| T1 | SB-004 | 顶部大格开场 | 3 | 103 |
| T2 | SB-027 | 上方两格 + 底部大格 | 3 | 103 |
| T3 | SB-011 | 三横条 | 3 | 29 |
| T4 | SB-033 | 左大竖格 + 右两格叠 | 3 | 85 |
| T5 | SB-035 | 右大竖格 + 左两格叠 | 3 | 31 |
| T6 | SB-040 | 2×2 四格 | 4 | 189 |

（T7 SB-041 四横条因槽位易跨格，全书未用。）

### 气泡规格

- 每页 3–4 个气泡（1 个 `caption` + 2–3 个对白/喊话）；`style` 仅用 `caption` / `round` / `shout`（复核阶段可用 `bare_box` 就地利用模型预画气泡）。
- 字数/断行：`caption` ≤48 字、每行 ≤12 字、2–4 行（size 21, max_w 300）；`round` ≤34 字、每行 ≤5 全角字、≤4 行（size 26, max_w 170）；`shout` ≤24 字、每行 ≤5 字、≤3 行（size 28, max_w 195）。断行一律显式 `\n`。
- 几何：`slot` 取自版式可用槽位；`face` 为说话人脸部框 `[fx, fy, fw, fh]`（0–1 分数）；`tail_to` 为尾巴尖（一般取 face 中心 + 0.005 偏移）。
- 尾巴长度上限 160px；`comic_lettering.py` 会把尾楔几何截断到 `face` 框上沿（见 §5），避免穿脸——因此 `face` 必须与实际画出的脸位一致。

## 2. 校验 validate_story.py

```bash
python3 pipeline/validate_story.py volumes/story/ch01.json
python3 pipeline/validate_story.py --no-sim volumes/story/ch01.json   # 只查结构，不模拟排版
```

检查项：9 页结构、panels 3/4 格、英文提示词无中文、`desc` ≥160 字符（>1600 告警）、锚点角色出现即须整句锚定、旗幡无字提示、禁用画风词、气泡数与文案字数/行宽、`slot`/`face`/`tail_to` 合法性，并对每页做离线排版模拟（气泡越界/重叠/压脸/尾巴穿物/距说话人过远/读序回跳等告警）。

全书 60 回当前状态：**0 error / 4 warning**（第 18、23、26 回共 4 个气泡未填 `face` 框，仅影响模拟提示与尾尖兜底，成图已目检通过，保留现状不改）。

## 3. 生成页面工程文件 build_pages.py

```bash
python3 pipeline/build_pages.py --chapters 1-15      # 按回
python3 pipeline/build_pages.py --chapters 1,2,3     # 按列表
python3 pipeline/build_pages.py --all                # 全部 60 回
python3 pipeline/build_pages.py --chapters 1 --simulate   # 只校验+模拟，不写文件
```

对每回读取 `volumes/story/chNN.json`，校验后为每页写出：

- `页-0N/prompt.txt`：`layout_en` + `STYLE` + `SETTING: setting_en` + 各格 `PANEL i (pos): desc` + `TEXT RULE … {leave}`；
- `页-0N/气泡表.json`：字号、槽位、实际坐标、face、tail、文字（`common.make_spec()` / `optimize_spec()` 会把有几何告警的气泡换槽位修复）；
- `分镜脚本.md`：本回逐页分镜、累计气泡表、复现命令。

> `build_pages.py` 只重建文本提示词与气泡表，不生成/修改图片。本仓库 60 回 540 页的 `prompt.txt` / `气泡表.json` / `分镜脚本.md` 已在打包时用仓库内脚本全量重建核对一致（0 差异，0 告警）。

## 4. 生图 strata_image.py

需要兼容 Strata / OpenAI Images 接口的文生图服务。配置 `~/.config/strata-image.json`（`chmod 600`，**不进仓库**）：

```json
{"base_url": "http://127.0.0.1:18080", "api_key": "…"}
```

```bash
python3 pipeline/strata_image.py --prompt-file prompt.txt --size 1088x1536 --seed 101 --out 无字页.png
```

- 全书约定：无字页 1088×1536，`seed = 回号 × 100 + 页码`（如第 1 回 P01 = 101），
  页面提示词已含「无字、无气泡、无留白框」约束；
- 批量队列 `run_batch.py`：生图 → 叠字 → 加页脚，支持断点续跑（状态写 `build/run/queue_state.json`）：
  ```bash
  python3 pipeline/run_batch.py --chapters 1-15
  python3 pipeline/run_batch.py --all --only-missing
  ```
- 单页重画 `regen_pages.py --pages 4-2,6-1 --seed-offset 1000`（会加严「不画气泡」提示词，换 seed 重跑该页）。
- 文件默认落位：`页-0N/无字页.png`（+ `无字页.meta.json` 记录生成信息）。

## 5. 叠字 comic_lettering.py（图字分离核心）

```bash
python3 pipeline/comic_lettering.py --page 无字页.png --spec 气泡表.json --out 成品页.png
```

- 加载内置 `skills/yemo-comic-generator/scripts/lettering.py` 的排版引擎（字体、折行、字号降档、气泡绘制）；
- 仓库包装层对 `round`/`shout` 气泡重写了 `draw_bubble` 的**尾楔绘制**：从气泡轮廓（含尖刺谷口）向 `tail_to` 连线，若穿过 `face` 框则把尖端截在 face 框上沿外 4px，并限制尾长（默认 `max_length=160`）；尾楔基座必须两侧都落在气泡轮廓内；
- 字体：`/System/Library/Fonts/Hiragino Sans GB.ttc`（可用 `COMIC_FONT` 覆盖）；字号层级 旁白 21 < 对白 26 < 喊话 28，装不下自动降档至 20；
- 成品页尺寸仍为 1088×1536，随后由页脚脚本扩展到 1088×1582。

## 6. 页脚 add_footer_fx3.py

```bash
python3 pipeline/add_footer_fx3.py --in 成品页.png --out 成品页.png \
  --chapter "第一回 省诈书水镜留元直" --right "第一卷 · 龙起荆襄"
```

在图片底部追加 46px 纸色条（纸色 244,239,228；顶部 2px 朱红线；宋体墨字 58,51,42）：左「《反三国志》· 回目」／右「卷次 · 卷名」。只为成品页加，无字页与扉页不加。`run_batch.py` 会自动调用。

## 7. 质检

```bash
python3 pipeline/make_qc.py --vol 1                     # 自动质检 → volumes/<卷>/质检汇总.md
python3 pipeline/scan_bubbles.py --vol 1                # 扫描大块纯白区（疑似模型自绘空泡/白块）
```

- `make_qc.py`：核对文件齐全（扉页/无字页/成品页/prompt/气泡表/成品页.report.json）、尺寸（1088×1536 / 1088×1582）、提示词规则与禁词、lettering report 状态与警告、气泡占比、耗时统计；输出 `质检汇总.md`。
- `scan_bubbles.py`：把页面缩小 4 倍找 >232 亮度的连通白块，列出候选供人工裁图判别（模型自绘空泡 vs 天空/白袍/白旗等合理亮部）。
- 人工目检 rubric（《反三国志》复核沿用）：逐页看整页小图 + 四象限原生裁图 + prompt/气泡表，核对：人物锚定句（脸、须发、衣甲、兵器、配色）、锚点兵器是否缺失或被格边裁成细杆、旗幡/匾额/书信是否出现文字印章拟声词、气泡是否压脸/越格/贴边、尾尖是否指错人、留白 `leave` 是否被占、版式格数是否正确、须色/帽饰/次要人物数量等。
- 判定尺度：缺锚点兵器、兵器被裁断、旗幡正字、须色冲突、缺帽、气泡压脸、尾尖指错、`leave` 被占、竖格多余横分隔线/格数错乱致气泡落错格 → FAIL；旧版既存偏差、次要人物数量/非关键色偏差、气泡表 face 与实脸小偏差记「备注(不改)」。
- 同一页连续重画 3 次仍不过：记录根因并跳过（保留当前版），不无限重试。

### 本轮复核结果（2026-12）

- 重审 58 页：**56 PASS / 2 保留 FAIL**（详见 [qc-review-2026-12.md](qc-review-2026-12.md)）；
- 第一卷逐页目检与自动质检记录：`volumes/第一卷-龙起荆襄/目检记录.md`、`质检汇总.md`。

## 8. 合成 PDF make_pdf.py

```bash
python3 pipeline/make_pdf.py --vol 1 --out 反三国志-第一卷-龙起荆襄.pdf --quality 84
```

按卷收集 `00-卷首/封面.png`、`目录-*.png`，每回 `页-00-扉页/扉页.png` + `页-01..09/成品页.png`，JPEG 重编码后手写 PDF 1.5 合成 A4 竖版。四卷繁體版 PDF 已随 CxC 上架素材产出，并归档在 `finished/繁體版/extras/`（约 218MB）；简体版 PDF 可由本脚本复现。

## 9. 繁體版与 CxC 上架素材 build_hant_fx3.py

```bash
pip install opencc-python-reimplemented fonttools
# 先生成扉页 / 卷首封面 / 卷首目录（纯字体排版，不依赖生图）
python3 pipeline/make_cover.py --vol 1
python3 pipeline/make_front.py --vol 1
python3 pipeline/make_titles.py --chapters 1-15
# 注意：build_hant_fx3.py 需要本地已有渲染好的 页-00-扉页/扉页.png 与 页-0N/无字页.png
# 繁體版素材
python3 pipeline/build_hant_fx3.py            # 全量四卷 60 回
python3 pipeline/build_hant_fx3.py --only vol1
```

输入：`volumes/<卷>/<回>/页-00-扉页/扉页.png`、`页-0N/无字页.png` + `页-0N/气泡表.json`（**需要在本地先生成 PNG**，仓库未收录）。
输出（默认 `build/cxc-hant/`，可用 `CXC_HANT_OUT` 覆盖）：

- `chapters/第一卷/01-省詐書水鏡留元直/001.jpg … 010.jpg`：每話 10 頁（001 扉頁 + 009 正文），OpenCC `s2tw` 台港繁體 + 专名修正表（`FIXES`，如 伏后/皇后/太后、范、朴、準→准、嶽/岳 等），重新叠繁体字气泡 + 繁体页脚，1088×1582 JPEG；
- `章節封面/01-…jpg`：每回 1088×1088；
- `extras/封面-第X卷.jpg`、`目錄-第X卷.jpg`、`反三國志-第X卷-卷名-繁體版.pdf`；
- `作品封面.jpg`（1088×1088，来自 `art/draft-D.jpg`，可选）；
- `上架資訊.json`、`上架文案.md`：CxC 上架所需的作品简介、标签、章节清单（章節名/描述/封面/文件夹/页数）。
- 中间产物写 `build/_build_trad/`（可用 `CXC_HANT_WORK` 覆盖）；不修改任何原始简体文件。

本次交付的繁體版结果：60 話 / 600 頁，`issues=0 geometry_diffs=0`；四卷各约 55MB PDF。
仓库 `cxc/` 收录了本次实际使用的 `上架文案.md` 与 `上架資訊.json`；完整成品（600 頁 JPG、60 張章節封面、卷封/目錄、四卷 PDF）归档在 `finished/繁體版/`。

### CxC 上架结果

- 平台：CxC 創利市集（cxc.today），作品《反三國志》，book id `66159`，60 話 / 600 頁（每話 10 頁）；
- 上架為免費觀看、章節封面 1:1、繁體中文直排頁漫左翻；
- 上架后验收：公开作品页 `https://cxc.today/zh/@jiangshankunyu/book/66159` 标题/章节目录正常、`ERRORS: []`；抽查 6 話阅读器（ch21/32/45/46/53/60）图片 7/7 加载、标题正确、`ERRORS: []`。
- 上传/验收使用一次性浏览器自动化脚本（Playwright，凭据与 Token 均存于浏览器态/临时目录，**未进仓库**）。要自行上架可按 `cxc/上架文案.md` 手动建章，或基于 `cxc/上架資訊.json` 的章节清单写自己的上传脚本。

## 10. 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `FAN_COMIC_ROOT` | 仓库根 | 仓库根目录 |
| `COMIC_VOLUME_DIR` | `<repo>/volumes` | 卷目录根（`<VOL>/<vol_folder>/<folder>`） |
| `COMIC_STORY_DIR` | `<VOL>/story` | 分镜 JSON 目录 |
| `COMIC_CATALOG` | `<VOL>/catalog.json` | 60 回清单 |
| `COMIC_RUN_DIR` | `<repo>/build/run` | 队列状态与日志 |
| `COMIC_FONT` | `/System/Library/Fonts/Hiragino Sans GB.ttc` | 叠字/校验主字体 |
| `CXC_HANT_OUT` | `<repo>/build/cxc-hant` | 繁體版输出目录 |
| `CXC_HANT_WORK` | `<repo>/build/_build_trad` | 繁體版中间产物目录 |

## 11. 经验与已知限制

1. **气泡尾楔压脸（ch53 P01）**：固定 4 行气泡下缘 y≈252，`comic_lettering.py` 把尾楔钳在气泡表 `face` 框上沿（y≈382），楔长约 130px；该格为中等景，模型三次都把赵云头部画在气泡正下方（y≈286–350），从未落到 face 框（y≈386–440），实测尾楔压住右眼/右颊/嘴角。不动气泡表的前提下无法阻止楔穿脸 → 按 3 次上限保留当前版。
2. **跨格描述致格数膨胀（ch46 P06）**：SB-033 应为 3 格（左通高 + 右上 + 右下），该页 P2 desc 同时安排了李严 vs 鲜卑将（左中）与文鸯（右侧），模型把模板撑成 4 格，固定「马超」气泡（x740,y771）落入错误的中右格，尾尖指到文鸯持枪手/枪杆。经验：一页内每格只写属于该格的人物/事件，不要在一格 desc 里并列跨格动作。
3. **气泡 `slot` 与人物站位必须一致**：槽位固定但人物由模型自由摆放；desc 必须按 `face` 坐标把说话人写在对应区域，否则气泡尾尖会指空或指错人。
4. **禁词**：`vivid`、`glowing`、`glossy`、`spiky hair`、`large expressive eyes`、`saturated colors`、`cel shading`、`screentone`、`speed lines`、`manga`、`anime`、`Japanese` 等一律不写；描述光效用 `warm amber torchlight`、`flaring sparks` 这类自然语言。
5. **锚定句逐字复制**：写了锚定角色英文名就粘整句，模型才会稳定画出同一张脸/同一套衣甲兵器；C 方案（本轮）已统一为「出现则整句逐字包含一次」。
6. **页脚与页规格**：无字页 1088×1536；成品页追加 46px 页脚后 1088×1582；裁图/比对时注意 46px 偏移（不要居中裁切）。
7. **PDF 与 CxC 章节数**：每話 = 1 扉页 + 9 正文 = 10 頁；全書 60 話 = 600 頁。
