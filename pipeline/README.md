# pipeline · 脚本清单

所有脚本均以**仓库根目录为基准**、通过相对路径定位文件；默认卷目录为 `volumes/`，默认技能目录为 `skills/`。
需要更换数据目录时用环境变量（见下表），不改代码。

> macOS 上建议用系统自带 `/usr/bin/python3`（实测 Python 3.13 / Pillow 11 / numpy 2），或自备装好 `requirements.txt` 的 venv。
> 字体默认取 macOS 系统字体 Hiragino Sans GB / Songti，可用 `COMIC_FONT` 覆盖。

## 环境变量

| 变量 | 默认值 | 说明 |
|---|---|---|
| `FAN_COMIC_ROOT` | `<repo>` | 仓库根目录 |
| `COMIC_VOLUME_DIR` | `<repo>/volumes` | 卷目录根（`<VOL>/<vol_folder>/<folder>`） |
| `COMIC_STORY_DIR` | `<VOL>/story` | 分镜 JSON 目录 |
| `COMIC_CATALOG` | `<VOL>/catalog.json` | 60 回清单 |
| `COMIC_RUN_DIR` | `<repo>/build/run` | 队列状态、日志所在目录 |
| `COMIC_FONT` | `/System/Library/Fonts/Hiragino Sans GB.ttc` | 叠字/校验主字体 |
| `CXC_HANT_OUT` | `<repo>/build/cxc-hant` | 繁體版输出目录 |
| `CXC_HANT_WORK` | `<repo>/build/_build_trad` | 繁體版中间产物目录 |

## 核心流程脚本

| 脚本 | 作用 | 典型命令 |
|---|---|---|
| `common.py` | 公共模块：路径、提示词拼装、气泡表生成、离线排版模拟、story 校验、槽位优化、82 位人物英文锚定句 `ANCHORS` | 被其它脚本 `import` |
| `validate_story.py` | 校验 story JSON（结构 + 提示词规则 + 锚点 + 禁词 + 几何/文案警告） | `python3 pipeline/validate_story.py volumes/story/ch02.json` |
| `build_pages.py` | 从 `volumes/story/chNN.json` 生成每页 `prompt.txt`、`气泡表.json`、本回 `分镜脚本.md` | `python3 pipeline/build_pages.py --chapters 1-15` / `--all` / `--simulate` |
| `strata_image.py` | 生图客户端：读 `~/.config/strata-image.json`，调 `/images/generations` | `python3 pipeline/strata_image.py --prompt-file prompt.txt --size 1088x1536 --seed 101 --out 无字页.png` |
| `comic_lettering.py` | 叠字入口：加载内置 `skills/yemo-comic-generator/scripts/lettering.py`，并重写 `draw_bubble` 尾楔（截在 face 框上沿、max_length 160） | `python3 pipeline/comic_lettering.py --page 无字页.png --spec 气泡表.json --out 成品页.png` |
| `add_footer_fx3.py` | 在成品页底部追加 46px 纸色页脚（左书名·回目 / 右卷名） | `python3 pipeline/add_footer_fx3.py --in 成品页.png --out 成品页.png --chapter "第一回 省诈书水镜留元直" --right "第一卷 · 龙起荆襄"` |
| `run_batch.py` | 批量队列：生图 → 叠字 → 页脚，断点续跑（状态写 `build/run/`） | `python3 pipeline/run_batch.py --chapters 1-15 --only-missing` |
| `regen_pages.py` | 换 seed 重画指定页（加严「不画气泡」提示词） | `python3 pipeline/regen_pages.py --pages 4-2,6-1 --seed-offset 1000` |
| `make_cover.py` | 生成卷首 `00-卷首/封面.png`（1088×1536，纸纹底 + 竖排卷名） | `python3 pipeline/make_cover.py --vol 1` |
| `make_front.py` | 生成卷首 `00-卷首/目录-1.png`（15 回一页，1088×1536） | `python3 pipeline/make_front.py --vol 1` |
| `make_titles.py` | 生成各回章节扉页 `页-00-扉页/扉页.png`（1088×1536，调用 skill 的 `make_title.py`） | `python3 pipeline/make_titles.py --chapters 1-15` |
| `make_pdf.py` | 把卷首 + 各回扉页 + 正文成品页合成为 A4 竖版 PDF（JPEG 重编码） | `python3 pipeline/make_pdf.py --vol 1 --out 反三国志-第一卷-龙起荆襄.pdf --quality 84` |
| `make_qc.py` | 自动质检：文件/尺寸/提示词规则/report/气泡统计 → `volumes/<卷>/质检汇总.md` | `python3 pipeline/make_qc.py --vol 1` |
| `scan_bubbles.py` | 扫描成品页中「气泡表之外的大块纯白区域」（疑似模型自绘空泡）；`--montage` 输出裁图拼版 | `python3 pipeline/scan_bubbles.py --vol 1` |
| `build_hant_fx3.py` | 繁體版（CxC 上架素材）：OpenCC s2tw 專名修正、繁體重疊字 + 繁體頁腳、章節封面、卷封面/目錄、四卷 PDF、`上架資訊.json` / `上架文案.md` | `python3 pipeline/build_hant_fx3.py`（需 `opencc-python-reimplemented`、`fonttools`） |

## 说明

- 运行时生成的 PNG/PDF/日志默认写到 `volumes/` 与 `build/`，已被 `.gitignore` 忽略；完整繁體版上线成品归档在 `finished/繁體版/`（文本工程仍在 `volumes/`）。
- `build_hant_fx3.py` 需要本地已有渲染成品（`页-00-扉页/扉页.png`、`页-0N/无字页.png`）；仓库只含文本工程文件与最终成品，初次克隆后需先按 README 的快速开始渲染一遍。
- 全套脚本按 4 卷 60 回设计（每回 9 页正文 + 1 扉页）；若改回数/页数，改 `common.STORY_PAGES` 与 `volumes/catalog.json` 即可。
