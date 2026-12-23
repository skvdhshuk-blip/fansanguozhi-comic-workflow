# 画风指南（全书锁定）

> 本文件是《反三国志》漫画版唯一的画风事实源。所有分镜提示词都从这里取锚定词，不许临时改画风。
> 风格与《江山坤舆复》完全同源：**新国风墨线历史漫画**（细墨线、低饱和青蓝灰＋暖火光、纸纹质感、写实 6.5 头身、电影感构图）。

## 一、画风定位

- **画风名**：新国风墨线历史漫画（写实 6.5 头身，非 Q 版）
- **时代**：东汉末年 · 三国（《反三国演义》翻案世界）
- **路线**：文字模式 C · 图字分离（模型只画无字整页，文字/气泡/旁白/页脚全部脚本后期叠加）
- **页规格**：无字页 1088×1536 竖页；成品页加 46px 页脚后 1088×1582；章节扉页 1088×1536 不加页脚
- **读序**：国漫，左→右、上→下；传统页漫左翻

## 二、画风锚定词（英文，写进每一页提示词）

`pipeline/common.py` 的 `STYLE` 常量（`build_prompt()` 会原样拼进每一页）：

```text
Chinese historical manhua comic, new-Guofeng ink-line style set in the Three Kingdoms era of ancient China: fine black ink linework with brush-like varied lineweight, muted cel shading with painterly texture, realistic 6.5-head proportions, cinematic composition. Color palette: cold desaturated blue-grey and slate tones, with warm amber firelight and torchlight accents; restrained red accents only for banners, seals and blood. Textured paper-grain feel. High detail, no chibi.
```

### 线条 / 色彩 / 背景

| 项 | 规则 |
|---|---|
| 线条 | 外轮廓略粗、内部线细；头发成组块面，衣褶只出现在受力处；笔意粗细变化 |
| 全局色调 | 冷蓝灰 / 铅灰为底，暖琥珀火光与火把光为强调色 |
| 红色 | 极少量朱红，只用于旗幡、印与血 |
| 明暗 | 夜战/室内由火把、烛火、篝火由下往上打光；外景低角度天光 |
| 背景 | 大场面信息完整（营寨、城楼、江面、兵阵），特写/对话页简化留白 |
| 禁止 | 日漫风、高饱和、赛璐珞亮面、速度线/冲击线/网点、Q 版、3D 渲染、夸张表情 |

## 三、禁字令（图字分离 · 文字模式 C 全后加）

所有正文页生图提示词**必须**带上；中文旁白/对白/拟声词一律由 `pipeline/comic_lettering.py` 后期叠加（零错字、改台词只重排不重画）：

```text
TEXT RULE: Absolutely no text or glyphs anywhere in the artwork: no letters, no writing, no Chinese characters, no inscriptions or engravings on weapons, armor or walls, no calligraphy on banners or flags (every banner and flag is plain solid cloth), no speech balloons, no captions, no blank white frames, no sound effects, no watermark, no signature, no page border. Leave clean low-detail empty areas where captions and speech balloons will be placed later: {leave}. Keep faces and key actions unobstructed.
```

`{leave}` 由每页 story JSON 的 `leave` 字段填入，列出留给气泡/旁白的具体空位。

### 画面无字硬规则

- 旗幡一律素面布（`plain solid ... banner (empty cloth, no writing)`），不写旗号字、不画徽记文字；
- 城楼/门楣/匾额/招牌/卷轴/书信/竹简/帛书/酒旗/墓碑/盔甲兵器铭文一律无字；地图只画等高线与淡线路；
- 不出现气泡、旁白框、空白白框、拟声词、印章、水印、签名、页边框；
- **不要在 `desc` 里写** `Leave ... for a speech balloon / caption / text` 或 `balloon` / `caption` / `placeholder` / `white box` / `frame` 等词——模型会真的在画面上画出空白气泡或白方块。留白用自然构图句：`the upper-left corner is an empty stretch of plain pale sky`、`the lower-left side is open pale wall away from the faces`。
- `leave` 字段仍必填（平实地点短语，如 `pale sky at the top-left of panel 1, dark wall at the lower-right of panel 2, ...`）。

## 四、禁用词表

`pipeline/common.py` 的 `BANNED_STYLE_RE`（`validate_story.py` 命中会报 warn）：

```regex
Japanese|anime|\bmanga\b|screentone|halftone|speed ?lines|impact (?:frame|shading)|glossy|vivid|spiky hair|large expressive eyes|exaggerated (?:manga )?expression|cel[- ]shaded|cel shading|saturated colors
```

另避免：`big eyes`、`action lines`、`chibi`、`Q-version`、`cel-shaded`。动作与动势用自然语言写：`wind-driven dust`、`rain slanting across the frame`、`flaring sparks`、`sweeping diagonal motion`、`tight low-angle composition`、`the air taut around him`。

## 五、人物锚定句（C 方案）

- 全书共 **82 位**锚定角色，英文名 → 整句英文锚定句，表见 `docs/characters-anchors-en.md`，代码事实源为 `pipeline/common.py` 的 `ANCHORS`。
- 规则：只要 `desc` 里出现锚定角色英文名（大小写敏感；所有格也会触发，如 `Xu Shu's mother` 会同时命中 `Xu Shu`），就必须把对应整句**逐字复制**进该格 `desc`，整句只出现一次，不得改写/缩写。
- 未列入表的次要人物**不要起英文名**，用普通名词：`a Wei cavalryman in dark armor`、`an old servant in a grey robe`、`a shrieking warhorse`。
- 服装/须发/兵器/年龄以锚定句为准；全书人物一致性检查按此表逐章核对。

## 六、分镜 desc 写作规则

- 全英文；每格 `desc` 160–1600 字符（脚本告警线 1600）。必须写到：镜头景别/角度、谁在画面哪里（左/中/右、前/中/后景）、外貌衣着、动作表情、道具武器、环境细节、光影色调、情绪气氛、最后写该格留白位置。
- 每格画面独立可画：不要写「上一格/下一格」；不要写分屏（split panel）；一格里只画一个连续场景。
- 人物站位/脸位必须与气泡 `slot`/`face` 对应（气泡槽位在左下 → 把说话人画在左下偏中，并留空左下角）。
- 提到 `flag`/`banner` 就必须带 `(plain solid cloth, no writing)` 之类无字说明。
- 详细故事结构与气泡几何规则见 `docs/story-json-guide.md`。
