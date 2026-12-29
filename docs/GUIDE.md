# 单文件离线刷题模板 · 使用与填充指南

本文档面向开发者与 AI Agent，说明如何将自定义题库 JSON 校验并注入 [`templates/quiz-template.html`](../templates/quiz-template.html)，生成可双击 `file://` 离线运行的单文件刷题网页。

---

## 1. 模板结构与关键锚点

空白模板只有 **2 个 `<script>` 块**，CSS、内联图标与字体均为纯本地资源（无外链、无渐变、无阴影）。复用时通常**不需要改动 `<style>`**。

| 锚点 | 默认内容 | 构建时行为 |
| :--- | :--- | :--- |
| `<title>` | `<title>离线刷题</title>` | 替换为课程标题 |
| `.subNav-title` | `<span class="subNav-title">离线刷题</span>` | 替换为课程标题 |
| `#courseTitle` | `<h2 class="h2_subject" id="courseTitle">离线刷题</h2>` | 替换为课程标题 |
| `#statTotal` / `#statFiltered` | `0` | 替换为总题数（运行时亦自动刷新） |
| 第 1 个 `<script>` | `window.QUIZ_DATA = {...};` | 替换为题库 JSON（单行） |
| 第 2 个 `<script>` 中的 `STORAGE_KEY` | `const STORAGE_KEY = "offline_quiz_state_v1";` | 替换为课程唯一键，避免进度冲突 |

> **安全转义**：向 `<script>` 注入 JSON 时，必须将 `</script`（不区分大小写）转义为 `<\/script`。[`scripts/build_quiz.py`](../scripts/build_quiz.py) 已自动处理。

---

## 2. 快速构建（推荐）

使用内置脚本校验并生成：

```bash
python scripts/build_quiz.py \
  --input examples/sample-quiz.json \
  --output dist/demo.html \
  --title "示例课程" \
  --storage-key "demo_quiz_state_v1" \
  --check-js
```

参数说明：

| 参数 | 必填 | 默认值 | 说明 |
| :--- | :---: | :--- | :--- |
| `-i, --input` | 是 | — | 题库 JSON 文件路径 |
| `-o, --output` | 是 | — | 输出单文件 HTML 路径 |
| `-t, --template` | 否 | `templates/quiz-template.html` | 自定义基础模板路径 |
| `--title` | 否 | `meta.courseName` | 覆盖 `<title>`、顶栏及侧栏标题 |
| `--storage-key` | 否 | `offline_quiz_state_v1` | 每门课程必须唯一 |
| `--check-js` | 否 | 关闭 | 调用 `node --check` 校验两段 `<script>` |

---

## 3. `window.QUIZ_DATA` 数据规范

完整机器可读定义见 [`schemas/quiz-data.schema.json`](../schemas/quiz-data.schema.json)，完整示例见 [`examples/sample-quiz.json`](../examples/sample-quiz.json)。

### 顶层结构

```json
{
  "meta": {
    "title": "课程名称 · 离线刷题",
    "courseName": "课程名称"
  },
  "chapters": [
    "第一章 示例模块",
    "第二章 进阶模块"
  ],
  "sections": []
}
```

### 支持的 5 种 `section.type`

| `type` | 适用题型 | 关键字段 |
| :--- | :--- | :--- |
| `single` | 单选题 / B 型配伍题（每小题展开完整 `options`） | `id`, `chapter`, `stem`, `options`, `answer`, `analysis` |
| `single_case` | 病例 / 材料单选（字段同 `single`） | 同 `single` |
| `term` | 名词解释 / 英译汉 | `id`, `chapter`, `stem`, `answer`, `keyPoints`（可选） |
| `short` | 填空题 / 简答题 | `id`, `chapter`, `stem`, `answer`, `keyPoints`（可选） |
| `essay` | 分屏综合分析 / 论述题 | `id`, `chapter`, `stem`, `subQuestions`, `answer`, `keyPoints` |

### 必填与校验规则

1. `question.id` 必须**全局唯一**，仅允许 ASCII 字母、数字、`-`、`_`。
2. `question.chapter` 必须**精确匹配** `chapters` 数组中的某一项，否则按章节筛选无法命中。
3. `single` / `single_case` 的 `answer` 必须存在于该题 `options[].key` 中；键盘快捷键默认支持 `A–E`（如选项超过 `E`，需将模板引擎中的 `/^[a-eA-E]$/` 扩展为对应字母范围）。
4. `section.examRef` 与 `section.description` 均为可选字段，**留空时不渲染对应标签或说明段落**。
5. 富文本渲染器会自动转义 HTML，**不要写入 `<br>`、`<table>` 等原始 HTML 标签**。

---

## 4. 前端渲染规则

- **富文本（`renderRichText`）**：答案与解析支持 `**加粗**`、行首 `- ` 无序列表、标准 GFM Markdown 表格（移动端横向滚动）。不支持 `#` 标题语法，小标题请使用 `**标题**`。
- **名词解释 / 英译汉**：
  - `section.id` 以 `vocab` 开头时，输入框标题/占位符切换为中文译名模式。
  - 其他 `term` 分区题干与填空/简答一致，呈纯文本显示，不附加外框与提示语。
- **主观题复习模式**：对 `term` / `short` / `essay` 生效。开启后直接展示「参考答案」与答案正文，隐藏草稿输入框、采分点自查、自评掌握度、`pitfall` 与 `memoryTip`。
- **来源标签配色（`sourceRef`）**：`"历年真题"` 显示浅红标签；以 `"拓展"` 开头显示浅蓝标签；其余值显示浅灰标签。
- **综合分屏（`essay`）**：若 `stem` 包含 `"\n请按序号回答：\n"`，左侧仅展示前半段材料，右侧按 `subQuestions` 生成独立作答框。
- **字号缩放**：顶栏 `A-` / `100%` / `A+` 控制 `--quiz-scale`，共 7 档（`85%`、`92%`、`100%`、`110%`、`120%`、`130%`、`140%`），点击百分比恢复默认。
- **标记导出**：`复制已标记` 将全部已标记题目写入剪贴板；`导出已标记` 离线下载 `<courseName>_已标记题目.md`。

---

## 5. 常见定制建议

- **多课程隔离**：为每门课指定不同的 `--storage-key`（如 `calculus_v1`、`linear_algebra_v1`），即可在同一浏览器独立保存进度。
- **纯平视觉调整**：所有新增样式均遵循无渐变、无阴影原则；若需更换主色调，在 `<style>` 末尾覆盖 `#3A8BFF` / `#2875E8` 相关选择器即可。
- **手动替换**：若不方便运行 Python，也可直接编辑模板副本中的 `<title>`、`.subNav-title`、`#courseTitle`、`#statTotal`、`#statFiltered`、`STORAGE_KEY` 和 `window.QUIZ_DATA`。
