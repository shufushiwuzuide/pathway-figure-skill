---
name: pathway-figure
description: Draw or source-preserving edit a biological mechanism/pathway figure from papers, tables, or case text. Extracts biological entities and interactions with verbatim evidence, maps them to gene/protein/receptor/complex/compartment classes and activation/inhibition/binding/PTM/recruitment/transport semantics, lays out receptor–cytosol–nucleus topology, encodes numeric data into colour/width with a matching legend, renders an editable layered SVG plus vector PDF and 300-dpi PNG in one matplotlib step (no external converter), and reads the figure back to verify every element, marker and legend. Use when asked to draw or edit a molecular mechanism, signalling pathway, gene-regulatory network, complex, or any source-bound biological figure; not for statistical analysis, experimental design, or decorative illustration without a source.
---

# 生物机制图与通路图：证据抽取 → 语义模型 → 一次性渲染 → 回读核验 → 交付

目标不是把名词连成一张“看起来像通路”的图，而是交付一张**每条边、每个区室、每种颜色编码都能回溯到输入材料**的机制陈述。Agent 负责阅读材料与生物判断；脚本负责确定性抽取、布局、渲染、回读与导出。全部工作进 `/app/work`，最终产物进 `/app/output`。

先完整读取 `/input/case.json`、`task.md` 和真实材料。**不得按领域标签、名称或常识补造材料中不存在的关系、位置或数值**。契约与结果字段见 `references/output-schema.md`。

## 必须遵守的科学约束

1. **证据先于绘制**：每条实体和关系必须有逐字 `evidence.quote` + locator + source；没有引文就拒画。论断只能弱于或等于原文强度。
2. **实体不混类**：基因/蛋白/受体/复合物/家族成员/小分子/细胞/过程分别写 `bio_class`。同一基因与其蛋白不得合并；同一分子在不同区室的状态用不同 id。
3. **关系语义可区分**：激活（箭头）、抑制（端杠）、结合（无线头）、磷酸化/泛素化/乙酰化/甲基化（带 P/Ub/Ac/Me 标签的箭头）、募集/转运（带标签箭头）。详见 `references/biological-rules.md`。
4. **方向未知不猜**：`direction: unknown` + 虚线 + `?`；间接证据 `direct: false` + 虚线。不凭典型通路常识补方向。
5. **区室位置可核验**：胞外→膜→胞质→核内层级用 `groups[].kind` 声明；跨膜受体必须穿过膜带。
6. **数值不裸画**：任何进入颜色/线宽/大小或**图表（charts）**的数值都要独立 `data_evidence`；编码值要数值型 `domain/range`，未报告值为 null 用 missing 色/默认宽/默认大小，绝不按 0 画。
7. **SVG 与 model.json 都是主源**：结构修改先改 model 再重渲染，禁止只改 SVG 文字或颜色制造“貌似已修复”。

## 工作流

```bash
export SKILL=/skills/weekly-skill PYTHONUTF8=1
mkdir -p /app/work /app/output
```

### Step 1 — 读输入并保底

确认 `case_id`、材料路径、是新建还是编辑、要求的 SVG/PNG/PDF 和 `output_contract`。先写一份保底 result.json：

```bash
python /skills/weekly-skill/scripts/init_result.py --case /input/case.json -o /app/output/result.json
```

`init_result.py` 把每个契约字段顶层置 null + 原因、`status: running`；材料缺失或 case 不可读也写清原因，不等待渲染。

### Step 2 — 解析材料，建立定位索引

```bash
python /skills/weekly-skill/scripts/parse_sources.py \
  --input <材料文件或目录> --out /app/work/materials_index.json
```

引文必须从该索引逐字复制（只可修 PDF 换行）。figure03 等主图对应的主要生物学原文优先于二手综述；材料明确提供的源数据表优先于从最终图片猜数。扫描件文字过少 → OCR 后重跑；仍不可读 → 只用可读部分并在 result.json 标缺口。

### Step 3 — 复制大纲并就地填写，抽取候选辅助判定

```bash
cp /skills/weekly-skill/assets/outline-template.json /app/work/model.json
python /skills/weekly-skill/scripts/extract_model.py \
  /app/work/materials_index.json --out /app/work/candidates.json
```

先把 `assets/outline-template.json` 复制为 `/app/work/model.json` 骨架，再逐项就地填实：实体
`id`/`label`/`bio_class`/`compartment`/`value`/`evidence`(+`data_evidence`)，关系 `from`/`to`/`type`/
`direction`/`direct`/`value`/`evidence`(+`data_evidence`)，组 `kind`/`members`/`evidence`，图表 `id`/
`type`/`categories`/`series`/`data_evidence`。不要从零手写，直接在骨架里改。`extract_model.py` 给出
**候选**实体、关系与图表（表格数值列→bar 候选）及定位，Agent 逐条判定：去假阳性、定
`bio_class`、定 `compartment`、定 `direction`/`direct`、定图表 `type` 与轴、补缺失的关系与区室组、把数值补上
`data_evidence`。不得把候选直接当答案。命名与关系规则见 `references/biological-rules.md`，schema 见
`references/model-schema.md`。

### Step 4 — 画前校验

```bash
python /skills/weekly-skill/scripts/model_check.py /app/work/model.json
```

error 必须修复（缺证据、bio_class 非法、from/to 悬空、跨膜实体不在膜组、数值无 data_evidence）。warning（candidate 未消解、方向未知、间接证据、值越域）是合法科学状态，保留进报告，不得靠编造消除。

### Step 5 — 一次性渲染 SVG + PDF + PNG

```bash
python /skills/weekly-skill/scripts/make_figure.py /app/work/model.json \
  -o /app/output/figure.svg --report /app/work/layout.json
```

matplotlib 单步产出：可编辑 SVG（文本保持 `<text>`、元素带 `id`=模型 id）、矢量 PDF（可选文字）、300-dpi 白底 PNG，无任何外部转换器依赖。膜渲染为跨膜蛋白穿过的膜带，不把受体当胞内节点。画布不足时加宽，不裁剪。`charts` 里每个已消解的图表单独渲染成 `figure_<chart id>.svg/.pdf/_300dpi.png`（bar/line/scatter，带轴标签与图例）；candidate 图表跳过并在报告里说明。

### Step 6 — 回读核验

```bash
python /skills/weekly-skill/scripts/verify_figure.py /app/work/model.json \
  /app/output/figure.svg --pdf /app/output/figure.pdf \
  --png /app/output/figure_300dpi.png --out /app/work/verify.json
```

逐项检查：SVG 良构且文本可编辑（非路径化）、每个实体/关系 id 与标签都在图内、图例存在、关系类型都在符号表内、PDF/PNG 存在且非空。fail=0 才记 complete；warn 如实列出。自动检查通过不替代目检：再打开 PNG 看膜名、组名、长标签与密集分支可读性。

### Step 7 — 组装结果

```bash
python /skills/weekly-skill/scripts/write_result.py \
  --case /input/case.json --model /app/work/model.json \
  --layout /app/work/layout.json --verify /app/work/verify.json \
  --change /app/work/change_log.jsonl \
  --svg /app/output/figure.svg --pdf /app/output/figure.pdf \
  --png /app/output/figure_300dpi.png --status complete \
  -o /app/output/result.json
```

result.json 回显 case 全部 `output_contract` 字段（`svg/png/pdf/entities/relations` 等映射到实际产物路径/内容），并带 `case_id`、`editable_source`、`exported_artifacts`、`entity_relation_table`、`verification_report`、`sources`、`uncertainty`、`change_records`。再跑契约终检：

```bash
python /skills/weekly-skill/scripts/check_result.py --result /app/output/result.json \
  --case /input/case.json --base /app/output
```

`check_result.py` 校验基线字段（case_id/status/sources/uncertainty）、`output_contract` 全覆盖
（未填字段必须带 null 原因）、以及声明的产物路径真实存在；fail 时看报告补缺口后重跑本步。最后抽查至少
3 个实体、3 条边、每个编码通道：SVG 引文命中材料、箭头与区室与材料一致、图例与 scale 一致。仅部分完成标
`partial`，不把 verify/export pass 当成“科学判断绝对正确”。

## 编辑已有 SVG（源保留）

局部编辑（改标签/标题/关系标签）：写 `edits.json`（ops: set_label / set_title / set_relation_label，每条带 reason），用 `edit_figure.py`，报告 `preserved_element_ids` 证明未动元素不变。结构/语义编辑（增删节点边、改方向、改数据色）必须改 model.json 后重渲染，脚本会拒绝直接改。

```bash
python /skills/weekly-skill/scripts/edit_figure.py /app/output/figure.svg \
  /app/work/edits.json -o /app/output/figure_edited.svg --change-log /app/work/change_log.jsonl
```

## 依赖

- 必需：Python 3.9+ 标准库（json/xml/zipfile/hashlib 建模、解析与回读）。
- 绘图：`matplotlib>=3.6`（唯一外部依赖）。评测环境 scientific-python 已预装；本机可
  `python -m pip install matplotlib`。缺失时 `make_figure.py` 记 limitation 并拒绝渲染，不伪造 SVG/PDF/PNG。
- 导出：matplotlib 单步产出可编辑 SVG + 矢量 PDF + 300-dpi PNG，无 cairosvg/浏览器/ImageMagick 依赖。

## 失败处理

每条 `uncertainty` 必须带 `category`，按题面三类**分别**说明——`material_missing`（材料缺失）/ `cannot_judge`（无法判断）/ `run_failed`（运行失败），不得混为一条笼统的「不确定」。

| 情况 | 处置 |
|-|-|
| 基因/蛋白同义或旧名 | 依原文区分 bio_class；权威 ID 无来源不填；合并/保留写 uncertainty |
| 方向缺失 | unknown + `?`；不凭常识补箭头 |
| 关系只有间接证据 | direct=false + 虚线；不升级成因果 |
| 区室冲突 | 保留有明确依据的位置，冲突写 uncertainty；仍冲突则 partial |
| 数值有值无 data_evidence | model_check error，先回源补证据 |
| 扫描件/缺图 | 可读多少用多少；不可验证部分 null + 原因 |
| 元素过密 | 增大画布或拆成有来源关系的子图，绝不缩小到不可读 |
| 字体缺失 | 记录并降级；SVG 文本保持可替换字体族，不路径化 |

## 适用边界与最小示例

本 Skill 不做统计检验、差异分析、实验设计，也不画无来源的装饰性示意；只把材料陈述的关系、位置与数值按源强度变成可编辑、可导出、可核验的机制图。

最小示例见 `examples/synthetic-rtk/`：一个**明确标注的非真实合成接口夹具**（配体→跨膜受体→磷酸化→核转位→转录→负反馈→未知方向→数据编码），演示完整接口，不含任何正式案例答案。

```bash
python /skills/weekly-skill/scripts/model_check.py examples/synthetic-rtk/model.json
python /skills/weekly-skill/scripts/make_figure.py examples/synthetic-rtk/model.json -o /app/work/example.svg --report /app/work/example-layout.json
python /skills/weekly-skill/scripts/verify_figure.py examples/synthetic-rtk/model.json /app/work/example.svg --pdf /app/work/example.pdf --png /app/work/example_300dpi.png --out /app/work/example-verify.json
```
