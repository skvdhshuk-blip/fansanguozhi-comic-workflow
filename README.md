# 《反三国志》漫画工作流 · Fansanguozhi Comic Workflow

把周大荒《反三国演义》（1930，公有领域）改编成 **4 卷 · 60 回 · 600 页** 历史漫画《反三国志》的全套工程文件、脚本、Markdown 文档与 skill。
基于 [夜秣漫画生成器](skills/yemo-comic-generator/) 的 **「文字模式 C · 图字分离」** 路线：模型只画无字整页，中文气泡、旁白、页脚全部由脚本精确排版叠加——零错字、改台词不用重画。

<p align="center">
  <img src="preview/01-cover.jpg" width="380" alt="《反三国志》封面">
</p>

<table>
  <tr>
    <td align="center"><img src="preview/02-toc.jpg" width="255" alt="第一卷目录"><br><sub>第一卷 龙起荆襄 · 目录</sub></td>
    <td align="center"><img src="preview/03-ch01-p01.jpg" width="255" alt="第一回 P01"><br><sub>第一回 省诈书水镜留元直 · P01</sub></td>
    <td align="center"><img src="preview/04-ch03-p03.jpg" width="255" alt="第三回 P03"><br><sub>第三回 借刀杀人周郎设计 · P03</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="preview/05-ch15-p06.jpg" width="255" alt="第十五回 P06"><br><sub>第十五回 吴蜀仇雠阿瞒称帝 · P06</sub></td>
    <td align="center"><img src="preview/06-ch21-p03.jpg" width="255" alt="第二十一回 P03"><br><sub>第二十一回 赵子龙截江败吕蒙 · P03</sub></td>
    <td align="center"><img src="preview/07-ch32-p08.jpg" width="255" alt="第三十二回 P08"><br><sub>第三十二回 偃师县曹彰战马超 · P08</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="preview/08-ch46-p07.jpg" width="255" alt="第四十六回 P07"><br><sub>第四十六回 邢台县孟起走曹彰 · P07</sub></td>
    <td align="center"><img src="preview/09-ch60-p09.jpg" width="255" alt="第六十回 P09"><br><sub>第六十回 深杯浮白铁案掀翻 · P09</sub></td>
    <td></td>
  </tr>
</table>

> 画风：**新国风墨线历史漫画**（细墨线、低饱和青蓝灰＋暖火光、纸纹质感、写实 6.5 头身）；读序：国漫左→右、上→下（CxC 繁体版为页漫左翻）；页规格：无字页 1088×1536，成品页 1088×1582（+46px 页脚），扉页 1088×1536 无页脚。

## 成果一览

| 项目 | 数字 |
|---|---|
| 卷 | 4 卷：第一卷《龙起荆襄》/ 第二卷《长安风云》/ 第三卷《洛阳决战》/ 第四卷《一统山河》 |
| 章 | 60 回（每卷 15 回；每回 1 扉页 + 9 正文） |
| 总页数 | **600 页** = 60 回 × 10 页（另每卷卷首封面/目录各 1 张） |
| 分镜源数据 | 60 份 story JSON（540 页正文分镜） |
| 页面工程文件 | 540 份 `prompt.txt` + 540 份 `气泡表.json` + 60 份 `分镜脚本.md` |
| 人物锚定 | 82 位角色英文锚定句（`common.ANCHORS` / `docs/characters-anchors-en.md`） |
| 版式 | 6 套：SB-004 / SB-027 / SB-011 / SB-033 / SB-035（3 格）、SB-040（2×2 四格） |
| 提示词规模 | 3228–6479 字符/页（均值 4368） |
| 气泡密度 | 每页 3–4 个（1 旁白 + 2–3 对白/喊话）；台词为代码排版，零错字 |
| 自动校验 | `validate_story.py`：60/60 回 **0 error**；4 条 warning（3 回共 4 个气泡未填 `face` 框，保留）；`build_pages.py --all` 540 页 `sim=ok` |
| 目检 / 复核 | 四卷目检完成；2026-12 重点重审 58 页：**56 PASS / 2 保留问题**（根因记录在案，3 次上限不重画） |
| 繁體版 / CxC | 全量重建 60 話 / 600 頁（`issues=0 geometry_diffs=0`）；已上架 CxC《反三國志》book 66159，35 话有更新的页面全部 `patched`；公开页 + 6 话阅读器验收 `ERRORS: []` |
| 成品归档 | `finished/繁體版/`：600 页成品 JPG + 60 张章封 + 卷封/目录 + 四卷 PDF（约 448MB） |
| 四卷 PDF | 繁體版各卷约 55MB（已入库 `finished/繁體版/extras/`；简体版可由 `make_pdf.py` 复现） |

## 工作流

```text
原著回目（周大荒《反三国演义》）
  → ① 设定/锚定（docs/：画风指南、人物锚定句）
  → ② 分镜 story JSON（volumes/story/chNN.json，每回 9 页）
  → ③ pipeline/validate_story.py 自动校验（结构 + 提示词 + 气泡几何 + 文案行宽）
  → ④ pipeline/build_pages.py 生成 prompt.txt / 气泡表.json / 分镜脚本.md
  → ⑤ pipeline/strata_image.py 生图（1088×1536 无字整页，seed = 回号×100 + 页码）
  → ⑥ pipeline/comic_lettering.py 叠字（无字页 + 气泡表 → 成品页）
  → ⑦ pipeline/add_footer_fx3.py 加 46px 页脚（成品页 1088×1582）
  → ⑧ 质检（make_qc.py / scan_bubbles.py + 逐页目检 rubric）
  → ⑨ pipeline/make_pdf.py 分卷 A4 PDF（简体）
  → ⑩ pipeline/build_hant_fx3.py 繁體版（OpenCC s2tw + 繁體重疊字 + 繁體頁腳 → CxC 上架素材）
```

完整说明见 **[docs/pipeline.md](docs/pipeline.md)**；脚本清单见 **[pipeline/README.md](pipeline/README.md)**；分镜写作规范见 **[docs/story-json-guide.md](docs/story-json-guide.md)**。

## 仓库结构

```text
.
├── README.md                 # 本文件
├── LICENSE                   # MIT（本项目；skills/ 另有原技能许可）
├── NOTICE                    # 第三方声明 + 不收录清单
├── requirements.txt          # pillow / numpy / opencc-python-reimplemented / fonttools
├── docs/
│   ├── pipeline.md           # 流水线详解（阶段、数据约定、质检、经验与已知限制）
│   ├── story-json-guide.md   # 分镜 story JSON 写作规范（供作者/子代理）
│   ├── style-guide.md        # 画风指南（唯一画风事实源）
│   ├── characters-anchors-en.md  # 82 位人物英文锚定句（分镜逐字引用）
│   └── qc-review-2026-12.md  # 58 页复核结论、2 个保留问题根因、CxC 上线验收记录
├── pipeline/                 # 脚本（全部相对仓库根路径，支持环境变量覆盖）
│   ├── common.py             # 公共模块：路径/提示词/气泡表/排版模拟/校验/锚定句
│   ├── validate_story.py     # 分镜 JSON 校验
│   ├── build_pages.py        # 生成每页 prompt.txt / 气泡表.json / 分镜脚本.md
│   ├── strata_image.py       # 生图客户端
│   ├── comic_lettering.py    # 叠字入口（skill 引擎 + 尾楔钳制）
│   ├── add_footer_fx3.py     # 46px 页脚
│   ├── run_batch.py          # 批量生图→叠字→页脚队列
│   ├── regen_pages.py        # 单页换 seed 重画
│   ├── make_cover.py / make_front.py / make_titles.py  # 卷首封面 / 目录 / 章节扉页
│   ├── make_pdf.py           # 手写 PDF 1.5 合成器（A4、JPEG 重编码）
│   ├── make_qc.py            # 自动质检汇总
│   ├── scan_bubbles.py       # 空泡候选扫描
│   ├── build_hant_fx3.py     # 繁體版 CxC 素材构建
│   └── README.md             # 脚本索引 + 环境变量
├── volumes/
│   ├── catalog.json          # 60 回清单（no/folder/title/en/vol/…）
│   ├── story/ch01..ch60.json # 60 份分镜源数据（540 页）
│   ├── 第一卷-龙起荆襄/       # 目检记录.md、质检汇总.md、15 回目录
│   │   └── 第一回-省诈书水镜留元直/
│   │       ├── 分镜脚本.md
│   │       └── 页-01..09/{prompt.txt, 气泡表.json}
│   ├── 第二卷-长安风云/ … 第四卷-一统山河/
├── finished/繁體版/           # 完整上线成品（见 finished/README.md）
│   ├── chapters/第一卷…第四卷/  # 60 话 × 10 页 = 600 页成品 JPG（1088×1582）
│   ├── 章節封面/              # 60 张 1:1 章节封面（1088×1088）
│   ├── extras/               # 四卷封面、目录 JPG + 四卷繁體版 PDF
│   └── 作品封面.jpg、上架文案.md、上架資訊.json
├── cxc/
│   ├── 上架文案.md            # CxC 上架用作品简介/标签/章节清单（繁體）
│   └── 上架資訊.json          # 60 话 600 页上架元数据
├── skills/
│   └── yemo-comic-generator/ # 夜秣漫画生成器 v2.2.0（MIT，原样收录）
└── preview/                  # 9 张压缩预览 JPG（封面、目录、7 张样页）
```

## 快速开始

**环境**：macOS（默认取系统字体 Hiragino Sans GB / Songti，可用 `COMIC_FONT` 覆盖）+ Python 3.10+。

```bash
pip install -r requirements.txt

# 1) 校验分镜（仓库内 60 份：0 error / 4 warning）
python3 pipeline/validate_story.py volumes/story/ch01.json

# 2) 从 story JSON 生成 prompt.txt / 气泡表.json / 分镜脚本.md（--simulate 不写文件）
python3 pipeline/build_pages.py --chapters 1 --simulate
python3 pipeline/build_pages.py --all

# 3) 生图（需 ~/.config/strata-image.json 指向 Strata 兼容服务；也可把 prompt.txt 丢给任意文生图模型）
cd "volumes/第一卷-龙起荆襄/第一回-省诈书水镜留元直/页-01"
python3 ../../../../pipeline/strata_image.py --prompt-file prompt.txt --size 1088x1536 --seed 101 --out 无字页.png

# 4) 叠字 + 页脚
python3 ../../../../pipeline/comic_lettering.py --page 无字页.png --spec 气泡表.json --out 成品页.png
python3 ../../../../pipeline/add_footer_fx3.py --in 成品页.png --out 成品页.png \
  --chapter "第一回 省诈书水镜留元直" --right "第一卷 · 龙起荆襄"

# 5) 质检 / 合成 PDF / 繁體版
python3 pipeline/make_qc.py --vol 1
python3 pipeline/make_pdf.py --vol 1 --out 反三国志-第一卷-龙起荆襄.pdf --quality 84
python3 pipeline/build_hant_fx3.py --only vol1
```

`strata_image.py` 配置示例见 `pipeline/README.md`；运行时生成的页面 PNG/PDF 默认写到 `volumes/` 与 `build/`（不入库），线上发布的完整成品已归档在 `finished/繁體版/`（600 页 JPG + 60 张章封 + 四卷 PDF）；想在本地复现整卷，按上述步骤 + `run_batch.py --chapters 1-15` 批量跑即可。

## 核心方法

- **图字分离**：整页无字生图 → `气泡表.json` 描述气泡槽位/字号/台词 → `comic_lettering.py` 叠字。文字为代码排版，笔画 100% 正确，改台词只重排不重画。
- **锚定句逐字复制（C 方案）**：82 位角色英文锚定句写在 `docs/characters-anchors-en.md`，分镜 `desc` 只要出现锚定角色英文名就整句逐字复制（只出现一次），保证 60 回人物脸、服、须发、武器一致。
- **禁字令**：提示词明确要求纯色无字旗（plain solid cloth）、刀身无铭文、门楣无匾、地图/书信无字、不画气泡与文字；所有文字层后加。`desc` 中不得出现 balloon/caption/placeholder 等词（模型会真的画空泡/白框）。
- **页规格与页脚**：无字页 1088×1536；成品页追加 46px 纸色页脚（左《反三国志》· 回目 / 右卷次·卷名）后 1088×1582；章节扉页 1088×1536 不加页脚。
- **气泡尾楔**：`comic_lettering.py` 把尾楔尖端截在 `face` 框上沿外 4px（max_length 160px），防止压脸；因此 `face` 坐标必须与实际人物位置一致。
- **质检三道闸**：`validate_story.py` 自动校验 → `make_qc.py` / `scan_bubbles.py` 自动质检 → 逐页目检（整页 + 四象限原生裁图 + prompt/气泡表）→ 58 页重点复核（56 PASS / 2 保留，根因记录）。
- **繁體版与上架**：`build_hant_fx3.py` 用 OpenCC s2tw + 专名修正表重排繁體文字与页脚，产出 CxC 章节目录、封面、PDF 与 `上架資訊.json`；已上线 CxC book 66159（60 话 / 600 页）。

## 质检记录

- [docs/qc-review-2026-12.md](docs/qc-review-2026-12.md) — 58 页复核结论、2 个保留问题（ch53 P01 气泡尾楔压脸、ch46 P06 跨格描述致格数膨胀）根因、CxC 上线验收（公开页 + 6 话阅读器 `ERRORS: []`）
- [volumes/第一卷-龙起荆襄/目检记录.md](volumes/第一卷-龙起荆襄/目检记录.md) — 第一卷逐页目检、6 页重画处理与保留项
- [volumes/第一卷-龙起荆襄/质检汇总.md](volumes/第一卷-龙起荆襄/质检汇总.md) — 第一卷自动质检明细（15/15，issues=0，warnings=0）
- [skills/yemo-comic-generator/references/](skills/yemo-comic-generator/references/) — 八项质检卡、读序与气泡规则、一致性硬档等原始规范

如实记录的范围：自动校验 60/60 回 0 error，但保留 4 条 `face` 框缺失 warning（ch18/ch23/ch26）；58 页重点复核中 ch53 P01、ch46 P06 两页 3 次重画仍不过，已记录根因并按上限跳过（当前版保留并已上线）；其余旧版既存偏差与轻微场景偏差记「备注(不改)」。

## 收录与不收录

**收录**：全部流水线脚本、画风/锚定/分镜写作规范、60 回 story JSON、60 份分镜脚本、540 页 prompt 与气泡表、`catalog.json`、第一卷目检与质检汇总、58 页复核记录、**完整繁體版上线成品（600 页 JPG + 60 张章封 + 卷封/目录 + 四卷 PDF，`finished/繁體版/`）**、CxC 上架文案与元数据、完整 yemo-comic-generator skill、9 张压缩预览 JPG。
**不收录**：原著《反三国演义》全文、简体无损 PNG 成品页（540 页约 1.35GB）与无字页/扉页工作 PNG（约 2.0GB）、封面原件、API Key / CxC 凭据、系统字体、运行日志与备份（体积、隐私原因）。

## 许可与致谢

- 本项目脚本与文档：[MIT](LICENSE) © 2026 skwang-uk
- 原著：周大荒《反三国演义》（1930，公有领域）
- 内置技能 `skills/yemo-comic-generator/`：**夜秣漫画生成器 v2.2.0**，[MIT](skills/yemo-comic-generator/LICENSE) © 2026 夜秣，原样收录以保持流水线可复现（第三方声明见 [NOTICE](NOTICE)）
- 画风与流水线沿用同作者前作《江山坤舆复》漫画工作流（`jiangshan-comic-workflow`）并针对 4 卷 60 回 / 繁體版 CxC 上架扩展

---

<sub>**English (short)** — A complete, reproducible production pipeline for *Fan Sanguo Zhi* (*The Reverse Romance of the Three Kingdoms*): a 4-volume / 60-chapter / 600-page Chinese historical manhua adapted from Zhou Dahuang's public-domain novel, built on the `yemo-comic-generator` skill with a **text-free image + code-driven lettering** workflow. This repo bundles the pipeline scripts (`pipeline/`), 60 story JSONs / prompts / bubble specs / storyboard docs (`volumes/`), style & character-anchor docs (`docs/`), Traditional-Chinese CxC publishing metadata (`cxc/`), the bundled skill (`skills/yemo-comic-generator/`), 9 preview images **and the complete published Traditional-Chinese release (600 finished pages + 4 volume PDFs) under `finished/`**. MIT licensed (bundled skill under its own MIT license).</sub>
