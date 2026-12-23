# 《反三国志》分回脚本（story JSON）写作指南

你是《反三国志》漫画改编流水线的「分回脚本」作者。你的唯一交付物是分配给你的 `story/chNN.json` 文件（每回 9 页，P01–P09）。

## 0. 必读文件（按顺序读，别跳）

1. 你负责的那一回原著文本（周大荒《反三国演义》原文，简体；本仓库不收录原文，沿用上游项目 `chapters/第XX回-*.txt`；**原文末尾的「异史氏曰……」是作者评论，不是剧情，禁止写进漫画**）。
2. `volumes/story/ch01.json` —— **范本**，格式、长度、气泡写法、几何坐标照它来。
3. `docs/characters-anchors-en.md` —— 人物英文锚定句（**逐字复制**）。
4. `volumes/catalog.json` —— 你的 `no` / `folder` / `title` / `vol_folder` 从这里取，不要写错。

## 1. 画风与产品定位

- 书名《反三国志》，改编自周大荒《反三国演义》（1930）。画风与《江山坤舆复》完全同源——**新国风墨线历史漫画**：细黑墨线（笔意粗细变化）+ 低饱和青蓝灰/铅灰色调 + 暖琥珀火光与火把光 + 极少量朱红（旗、印、血）+ 纸纹质感 + 写实 6.5 头身（不 Q 版），电影感构图。**不是**日漫：不要大眼、不要高饱和赛璐珞、不要速度线/冲击线/网点/夸张透视，也不要卡通或 3D 渲染。
- 每回固定 **9 页正文**（P01–P09；加章节扉页后 CxC 每话共 10 页），每页 3–4 格，页尺寸 1088×1536 竖页。
- 画面里**不允许出现任何文字、字母、汉字、招牌、旗号文字、印章、拟声词、对话气泡**。旗帜一律写 "plain solid ... banner (empty cloth, no writing)"。
- 每格都要在低细节处（天空、墙面、地面、烟雾、暗部）**留出干净空位**给气泡：用一句自然构图描述该区域是空旷背景，例如 `the upper-left corner is an empty stretch of plain pale sky`、`the lower-left side is open pale wall away from the faces`。**绝对不要**在 desc 里写 `Leave ... for a speech balloon / caption / text` 这类句子，也不要出现 balloon / caption / placeholder / white box / frame 等词（模型会真的在画面上画出空白气泡或白方块）。该页 `leave` 字段仍必填：用平实地点短语列出同样的空位（如 `pale sky at the top-left of panel 1, dark wall at the lower-right of panel 2, ...`），构建提示词时会把 `leave` 接进 TEXT RULE。
- **禁用词**（desc / setting_en / layout_en 里一律不出现）：manga、anime、Japanese、cel shading / cel-shaded、screentone / halftone、speed lines、action lines、impact frame、impact shading、chibi、Q-version、glossy、vivid / saturated colors、spiky hair、large expressive eyes、big eyes、exaggerated expression。写动势用自然语言：`wind-driven dust`、`rain slanting across the frame`、`flaring sparks`、`sweeping diagonal motion`、`tight low-angle composition`、`the air taut around him` 等。
- 提示词全英文；气泡台词用简体中文。

## 2. 结构（与 ch01.json 完全一致）

顶层：`no`（回号数字）、`folder`（catalog 的 folder）、`title`（catalog 的 title，8 字回目上半）、`summary`（25–60 字，一句话本回卖点）、`pages`（恰好 9 个，P01–P09）。

每页：
```json
{
 "page": "P01",
 "title_cn": "4–10 字小标题",
 "layout_id": "SB-004",
 "layout_name": "顶部大格开场",
 "layout_en": "见 §4 模板，逐字用模板",
 "setting_en": "25–60 词英文场次：地点、时间、光线、色调、气氛",
 "setting_cn": "中文场次（给分镜脚本用）",
 "panels": [
   {"pos": "top, wide establishing shot", "desc": "英文画面描述 350–1550 字符（硬上限 1600）"}
 ],
 "leave": "英文：留给气泡/旁白的 3 处空位，必须与各 bubble 的 slot 位置一致",
 "bubbles": [ ... ]
}
```

### 2.1 panels 规则

- `panels` 数量必须等于版式格数（3 或 4），顺序 = 分镜读序（左→右、上→下）。
- 每格 `desc`：**350–1500 字符**（脚本告警线 1600，超了会 warn）。必须写到：镜头景别/角度、谁在画面哪里（左/中/右、前/中/后景）、外貌衣着、动作表情、道具武器、环境细节、光影色调、情绪气氛、最后写留白位置。
- 人物称呼：只要在 `desc` 里出现 `characters_anchors.md` 左栏的英文名（大小写敏感，包括 `Xu Shu's mother` 这种所有格会同时触发 `Xu Shu`），就**必须把右栏整句逐字粘进该格 desc**。不在表里的次要人物**不要起英文名**，用普通名词（`a Wei cavalryman in dark armor`、`an old servant`、`a shrieking warhorse`）。写 `Guan Yu` 就粘全句，不要缩写或改写一个词。
- 不要用 `Xu Shu's mother` 这种触发写法；写成 `the old woman` / `his mother`。
- 避免出现 `flag`/`banner` 却漏写无字；写了就加 `(plain solid cloth, no writing)`。
- 每格画面要能独立画出来：不要把「上一格/下一格」写进 desc；不要写分屏（split panel）—一格里就一个连续场景。

### 2.2 bubbles 规则（最容易出错，逐条核对）

- 每页 **3–4 个气泡**（不超过 4 个；1 个 `caption` + 2–3 个对白）。`speaker` 必填（`旁白` / 人物名）。
- `style` 只用：`caption`（旁白框）、`round`（圆泡，默认）、`shout`（锯齿喊话泡）。**不用** `thought`、`oval`、`bare`（除非后面复核阶段）。
- 气泡按**读序**写：从上到下；同一横带先左后右。
- 台词用**简体中文**，从原文提炼，可口语化、可压缩，但不得改剧情、不得造原文没有的设定，不要剧透下一回。

**字数/断行硬规则（validate_story.py 会判 warn/error）：**
- `caption`：全文 ≤48 字（含标点），2–4 行，**每行 ≤12 字**。默认 `size 21`，`max_w 300`。
- `round`：全文 ≤34 字，**每行 ≤5 个全角字符（标点算 1 个）**，≤4 行。默认 `size 26`，`max_w 170`。
- `shout`：全文 ≤24 字，每行 ≤5 字，≤3 行。用 `"size": 28, "max_w": 195`。
- 换行用 `\n`。例：`"司马徽", "text": "此乃伪书！\n元直险些\n自误！"`（每行 5 字）。

**几何规则（[fx,fy,fw,fh] 为 0–1 分数；页面 1088×1536）：**
- 每个对白/喊话泡必须有 `slot`（见 §3）、`face`（说话人脸部框，约 `[cx, cy, 0.09, 0.09]`；小脸用 0.08）、`tail_to`（尾巴尖 = 脸部中心 + 0.005 偏移）。
- `slot` 必须落在**说话人所在的那一格内**（看 §3 各版式可用槽位），不能跨格。
- 气泡不能压住自己的 `face` 框（模拟会报「气泡压住了脸」）。做法：先想好 face 位置，再选同格内、与 face 不重叠的 slot；face 尽量放在离该 slot 约 60–140px 的地方（例如 slot 在左下，就把人物画在左下角偏右，face 取 `[0.21, 0.70, 0.09, 0.09]` 这种）。
- 尾巴长度上限 160px（气泡中心→tail_to）；因此 **face 中心距气泡中心 ≤ ~170px**，否则会报「气泡距说话人 Npx 建议移近」。`tail_to` 放在 face 中心附近即可，且别让尾巴穿过别的气泡或保护框。
- **相邻气泡回跳警告**：后一句气泡若比前一句更靠右、且其顶部低于前一句底部（即纵向范围重叠），会报「后一句更靠右且纵向重叠」。避免方法：同一行的一对气泡不要用同一纵向带——右边那个改用更低的带（如左下 `lower-left` + 右下 `bottom-right`），或者调整读序（先上后下）。
- 气泡互不重叠；气泡不越出页面。`caption` 不放 `face`/`tail_to`。
- 每页的 `leave` 字段写对应 slot 的空位说明（仅给分镜脚本参考；**提示词不会使用它**，提示词只用 desc）。

## 3. 版式模板与可用槽位

槽位坐标（页面级）：`top` y=18；`upper` y=300；`mid` y=600；`lower` y=900；`bottom` y=H-22-h（约 1370–1420）。`left` x=24；`right` x=1088-24-w。气泡宽度 w 约：旁白 210–300；圆泡 130–170（3–5 字宽）；喊话泡 160–200。

| 模板 | layout_id | layout_name | layout_en（逐字复制） | 各格可用槽位（左列/右列） |
|---|---|---|---|---|
| T1 | SB-004 | 顶部大格开场 | A 3-panel Chinese historical manhua comic page, 1 wide panel on top and 2 panels below (top-bottom layout), clean black ink panel borders with narrow white gutters. | 格1（顶部通栏 y0–737）：`top-left` `top-right` `upper-left` `upper-right` `mid-left` `mid-right`（泡高≤130 才用 mid）；格2（左下 x0–533,y768–1505）：`lower-left` `bottom-left`；格3（右下 x555–1088,y768–1505）：`lower-right` `bottom-right` |
| T2 | SB-027 | 上方两格 + 底部大格 | A 3-panel Chinese historical manhua comic page, 2 panels on top and 1 wide panel below (top-bottom layout), clean black ink panel borders with narrow white gutters. | 格1（左上 x0–533,y0–737）：`top-left` `upper-left` `mid-left`；格2（右上 x555–1088,y0–737）：`top-right` `upper-right` `mid-right`；格3（底部通栏 y768–1505）：`lower-left` `lower-right` `bottom-left` `bottom-right` |
| T3 | SB-011 | 三横条 | A 3-panel Chinese historical manhua comic page with three horizontal panels stacked vertically (top, middle, bottom), clean black ink panel borders with narrow white gutters. | 格1（y0–492）：`top-left` `top-right` `upper-left` `upper-right`；格2（y522–998）：`mid-left` `mid-right` `lower-left` `lower-right`；格3（y1029–1505）：`bottom-left` `bottom-right` |
| T4 | SB-033 | 左大竖格 + 右两格叠 | A 3-panel Chinese historical manhua comic page with one tall panel on the left and two panels stacked on the right, dramatic diagonal gutters, clean black ink panel borders with narrow white gutters. | 格1（左通高 x0–588）：`top-left` `upper-left` `mid-left` `lower-left` `bottom-left`；格2（右上 x609–1088,y0–737）：`top-right` `upper-right` `mid-right`；格3（右下 x609–1088,y768–1505）：`lower-right` `bottom-right` |
| T5 | SB-035 | 右大竖格 + 左两格叠 | A 3-panel Chinese historical manhua comic page with two panels stacked on the left and one tall panel on the right, dramatic diagonal gutters, clean black ink panel borders with narrow white gutters. | 格1（左上 x0–479,y0–737）：`top-left` `upper-left` `mid-left`；格2（左下 x0–479,y768–1505）：`lower-left` `bottom-left`；格3（右通高 x500–1088）：`top-right` `upper-right` `mid-right` `lower-right` `bottom-right` |
| T6 | SB-040 | 2×2 四格 | A 4-panel Chinese historical manhua comic page in a 2×2 grid, clean black ink panel borders with narrow white gutters. | 格1（左上）：`top-left` `upper-left`；格2（右上）：`top-right` `upper-right`；格3（左下）：`lower-left` `bottom-left`；格4（右下）：`lower-right` `bottom-right` |
| T7 | SB-041 | 四横条 | A 4-panel Chinese historical manhua comic page with four horizontal panels stacked vertically, clean black ink panel borders with narrow white gutters. | 格1：`top-left` `top-right`；格2：`upper-left` `upper-right`；格3：`mid-left` `mid-right` `lower-left`（泡高小）；格4：`bottom-left` `bottom-right` |

**版式搭配建议**：每回 9 页，**相邻两页不要用同一版式**；大场面（战役、对峙、群像）用 T2 底部通栏或 T1 顶部通栏；对话/过场用 T4/T5；四格用 **T6（SB-040）** 表现快节奏多人物或连续动作（**T7 四横条的槽位高度容易跨格，不要用**）；每回**至少 3 页是 T6 四格**，分散在 P04–P09 的高潮段。其余用 3 格（T1–T5）。

**常用安全槽位组合（几何已验证通过，直接照抄 slot / face / tail_to 与气泡顺序）：**
- **T1（SB-004）**：`caption top-left` → `upper-right`（face `[0.70, 0.34, 0.09, 0.09]`, tail_to `[0.745, 0.385]`）→ `lower-left`（face `[0.21, 0.70, 0.09, 0.09]`, tail_to `[0.256, 0.745]`）→ `bottom-right`（face `[0.72, 0.80, 0.08, 0.08]`, tail_to `[0.76, 0.84]`）
- **T2（SB-027）**：`caption top-left` → `upper-right`（face `[0.72, 0.23, 0.08, 0.08]`, tail_to `[0.76, 0.27]`）→ `mid-left`（face `[0.22, 0.40, 0.09, 0.09]`, tail_to `[0.265, 0.445]`）→ `lower-right`（face `[0.64, 0.66, 0.09, 0.09]`, tail_to `[0.69, 0.71]`）
- **T3（SB-011）**：`caption top-left` → `top-right`（face `[0.70, 0.16, 0.09, 0.09]`, tail_to `[0.745, 0.205]`）→ `lower-left`（face `[0.26, 0.50, 0.09, 0.09]`, tail_to `[0.305, 0.545]`）→ `bottom-left`（face `[0.21, 0.78, 0.09, 0.09]`, tail_to `[0.256, 0.825]`）
- **T4（SB-033）**：`caption top-left` → `upper-right`（face `[0.72, 0.10, 0.09, 0.09]`, tail_to `[0.765, 0.145]`）→ `lower-left`（face `[0.20, 0.48, 0.09, 0.09]`, tail_to `[0.245, 0.525]`）→ `bottom-right`（face `[0.72, 0.80, 0.08, 0.08]`, tail_to `[0.76, 0.84]`）
- **T5（SB-035）**：`caption top-left` → `top-right`（face `[0.79, 0.14, 0.08, 0.08]`, tail_to `[0.835, 0.185]`）→ `upper-left`（face `[0.21, 0.32, 0.09, 0.09]`, tail_to `[0.256, 0.365]`）→ `lower-right`（face `[0.79, 0.72, 0.08, 0.08]`, tail_to `[0.835, 0.765]`）
- **T6（SB-040）A 式**：`caption top-left` → `upper-left`（face `[0.215, 0.255, 0.09, 0.09]`, tail_to `[0.265, 0.305]`）→ `lower-left`（face `[0.26, 0.63, 0.09, 0.09]`, tail_to `[0.31, 0.68]`）→ `bottom-right`（face `[0.745, 0.79, 0.09, 0.09]`, tail_to `[0.795, 0.84]`）
- **T6（SB-040）B 式**：`caption top-left` → `top-right`（face `[0.68, 0.10, 0.09, 0.09]`, tail_to `[0.725, 0.145]`）→ `lower-left`（face `[0.21, 0.68, 0.09, 0.09]`, tail_to `[0.255, 0.725]`）→ `bottom-right`（face `[0.70, 0.81, 0.09, 0.09]`, tail_to `[0.745, 0.855]`）

用这些组合时，**desc 里要按 face 所在位置画人物**（例如 `upper-left` 的 face 在画面左上方，就把说话人放在该格左上区域）。若某页只用 3 个气泡，就删掉最后一个槽位，保持顺序不变。想放 2 个以上气泡在同一格时，自行用 validate_story.py 验证通过为准。

**槽位与留白对应**：若某格的气泡用 `lower-left`，desc 就要把**该格左下方**写成空旷背景（如 `the lower-left corner of this panel is an open pale wall away from the faces`），并把说话人的脸放在该格左下偏中位置（face 约 `[0.21, 0.70, 0.09, 0.09]`）；同一页的 `leave` 字段也按顺序并列这些空位（`pale wall at the lower-left of panel 2, ...`）。写 desc 时先定气泡位置，再把人物放到对应区域。**不要在 desc 里写 Leave / balloon / caption / placeholder / text 等词。**

**subagents 自查方法**（写完立即跑）：
```bash
python3 pipeline/validate_story.py volumes/story/ch02.json
```
必须做到：**0 条 `ERROR:`、0 条 `warn :`**（输出最后是 `✓ ch02.json ...`）。若报「气泡压脸 / 尾巴穿泡 / 建议移近 / 后一句更靠右 / 超宽 / desc 偏长」，按上文规则改坐标或断行，直到干净。

## 4. 剧情改编要求（全书 60 回）

- 忠实原著主线与人物关系（这是翻案小说：徐庶留下、诸葛亮早出山、马超入蜀、刘备得天下）。每回 9 页按原文时序取**最能代表本回的 9 个戏眼**，不要流水账；每页一个明确场景/情绪点，前后页要连贯（上一页的结果引出下一页）。
- 节奏建议：P01 承接上回/开场大场面或冲突爆发；P02–P04 铺陈推进（人物关系、计谋布置、行军对峙、伏笔）；P05 中点转折或意外；P06–P08 连续冲突推向高潮；P09 高潮定格/余波/收束，留一点下回悬念。
- 若本地留存旧 3 页版 `chNN.json`，可作剧情提炼参考（3 个主干戏眼仍要保留在 9 页里），但必须扩写成 9 页、重新分配版式/气泡/坐标；不要照搬旧的 3 页坐标。
- 人物年龄/称谓前后一致（孙策已死，孙权当家；徐庶先称单福后自报本名；刘备称玄德/皇叔；曹操建安年间为丞相/魏王，第十五回称帝）。
- 对话尽量用原文金句的简写版（如「不悔兄弟」是另一本书，不要串戏！）。
- 不写「异史氏曰」评论；不要把原文里的改朝换代议论写进画面。

### 各回戏眼提示（先读原文再定稿，以下只作导航）

- **第二回 战江夏孙氏雪前仇 让荆州刘牧惩后患**：徐庶母子团圆；刘表病亡、刘备领荆襄；孙权雪江夏旧仇；刘备让荆州、惩后患。
- **第三回 借刀杀人周郎设计 因虚作实曹相兴兵**：周瑜借刀杀人（挑动曹刘相争）；曹操因虚作实、兴兵南下/东进。
- **第四回 泄旧忿张绣投孙权 挫先声甘宁射乐进**：张绣怀旧忿投吴、泄露曹军虚实；甘宁一箭射乐进挫曹军先声。
- **第五回 小周瑜水陆破曹兵 矮张松东西贩蜀土**：周瑜水陆并进大破曹兵；张松（矮小貌陋、机敏）献西川图/贩蜀土。
- **第六回 巡江上赵子龙得图 取汉中夏侯渊耀武**：赵云巡江得（西川）图；夏侯渊取汉中、耀武扬威。
- **第七回 数抗命矫诏召马腾 联新婚开阁迎吕范**：曹操矫诏召马腾；孙刘联姻、开阁迎吕范（乔国老/吴国太）。
- **第八回 战合肥太史慈中箭 出潼关马孟起报仇**：合肥之战太史慈中箭（本书翻案，读原文看生死）；马超出潼关、破长安报父仇。
- **第九回 曹孟德计阻临潼县 诸葛亮兵伐白水关**：曹操临潼阻马超；诸葛亮伐白水关取西川。
- **第十回 马孟起间道入四川 管幼安捐躯蹈东海**：马超间道入蜀归刘备；管宁蹈海殉节（抗议曹操逼宫）。
- **第十一回 伏皇后策授传国玺 乔国老痛哭小东床**：曹操带剑逼宫；伏皇后密授传国玺；乔国老痛哭小东床（读原文，勿写错对象）。
- **第十二回 赋归宁孙夫人不归 下密诏汉献帝不密**：孙夫人归宁不返；献帝密诏泄露（伏完/穆顺）。
- **第十三回 铜雀台大宴论当途 金凤桥爱子陈天命**：铜雀台大宴论「当涂高」；金凤桥爱子陈天命（曹氏父子）。
- **第十四回 孙夫人雨泣葬江流 刘皇叔雪涕祭武担**：孙夫人投江（雨泣葬江流）；刘备雪涕祭武担。
- **第十五回 吴蜀仇雠阿瞒称帝 汉魏禅让子建出亡**：吴蜀反目；曹操称帝、汉魏禅让；曹植出亡。

### 第二卷《长安风云》戏眼提示（第 16–30 回）

- **第十六回 大复仇刘玄德兴师 小得胜夏侯渊败绩**：曹操称帝弑山阳公，刘备缟素发丧兴师；孔明升帐分兵，马超、黄忠取汉中斩夏侯渊。
- **第十七回 魏文长偷渡子午谷 马孟起再入长安城**：魏延暗渡子午谷，马超、姜维会师夹击；夏侯懋败死泾阳，徐晃弃潼关。
- **第十八回 侈亲征魏武帝逞兵 雪积憾马孟起奋武**：曹操亲征潼关，马超雪耻奋战夺其车盖；庞统遣张飞、关兴、张苞出宛洛牵制曹军。
- **第十九回 征旧部马岱旋武威 袭故智魏延渡壶口**：马岱回武威征四郡西凉兵；马超袭上党，魏延、王平渡河荡定并州。
- **第二十回 急援兵贾诩明联吴 扮舟商吕蒙暗袭蜀**：贾诩赴江东说孙权出兵援曹；吕蒙令军士白衣扮商船溯江暗袭巴陵。
- **第二十一回 赵子龙截江败吕蒙 庞士元巡城识向宠**：赵云截江火攻大破吕蒙；庞统巡城识向宠之才。
- **第二十二回 张翼德血战夺方城 关云长兵威震河北**：法正劝进、关羽出兵；张飞血战夺方城，曹仁曹洪退守叶县。
- **第二十三回 议迁都曹操还许下 领新军马岱出关中**：曹操议迁都、司马懿谏止还许下；马岱领西凉新军出关，马超夜渡白河破张郃。
- **第二十四回 孙仲谋两路攻荆州 赵子龙一军夺江夏**：孙权两路攻荆州，马超、张飞迎击；赵云破吕蒙水军，向宠血战夺江夏。
- **第二十五回 刘玄德正位汉中王 诸葛亮誓师长安道**：法正联衔劝进，刘备正位汉中王；孔明誓师长安，六路伐魏。
- **第二十六回 老黄忠奋威败徐晃 勇姜维设计赚曹真**：黄忠大破徐晃取阌乡，姜维设计赚曹真；魏延、马超并进。
- **第二十七回 诸葛瞻越险夺龙门 司马昭藏兵匿少室**：诸葛瞻、关索越险夺龙门；司马师、司马昭劫营少室，马超回救宜阳断浮桥。
- **第二十八回 张文远反攻围方城 庞士元智救袭郏鄏**：张辽反攻围方城，庞统将计就计，马超轻骑袭郏鄏；关羽救至，张辽夜退。
- **第二十九回 刘玄德驻跸荆州城 徐文响失机沔阳县**：刘备移驾荆州；蔡瑁、张允暗通东吴，赵云斩之；徐盛袭沔阳，赵云夫妇还救大破之。
- **第三十回 仙桃镇徐赵大鏖兵 皂角市关张双纵火**：赵云与徐盛、甘宁大战仙桃镇，马云騄刺死胡车儿；徐庶遣关平、周仓皂角市纵火，吕蒙焚夏口东退。

## 5. 交付与禁止事项

- 只写分配给你的 `story/chNN.json`；**不要改** `common.py`、`story/ch01.json`、chapters 或其他人的文件，不要生成图片。
- 写完后自跑 `validate_story.py` 并把最终 `✓ chNN.json ...` 无 error/无 warn 的结果贴进给你的回复；回复 ≤8 行，列出每页标题即可。
- 文件 UTF-8，JSON 缩进 1 个空格（`json.dumps(..., ensure_ascii=False, indent=1)` 风格），不要 BOM。
