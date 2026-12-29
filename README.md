# offline-quiz-template

单文件离线刷题网页模板与题库构建工具。纯本地运行（双击 `file://` 即可打开），无外部依赖、无网络请求、无渐变与阴影，适配桌面端三栏与移动端抽屉布局。

## 特性

- **单文件离线运行**：样式、图标与交互引擎全部内联于 [`templates/quiz-template.html`](templates/quiz-template.html)，无需部署服务器。
- **多题型支持**：支持 `single`（单选 / 配伍）、`single_case`（材料单选）、`term`（名词解释 / 英译汉）、`short`（填空 / 简答）、`essay`（左右分屏综合分析）。
- **主观题复习模式**：一键开启后直接展示参考答案，隐藏作答草稿框、采分点自查与自评按钮；常规模式保留完整草稿与自查功能。
- **富文本答案与表格**：答案和解析支持 `**加粗**`、`- ` 列表与 GFM Markdown 表格（移动端自动横向滚动）。
- **筛选与导出**：支持单题/整卷切换、按题型与章节筛选、错题/未答/已标记筛选、乱序刷题、复制本题、复制错题集、复制/导出已标记题目（`.md`）。
- **多档字号调节**：顶栏提供 `A-` / `100%` / `A+` 七档等比缩放（`85%`～`140%`），点击百分比恢复默认。
- **纯平无阴影视觉**：已移除全部 CSS 渐变与阴影，采用简洁实色与细边框分隔。
- **本地进度隔离**：按 `STORAGE_KEY` 自动将作答、标记、自评与视图状态持久化到 `localStorage`。
- **键盘与手势**：桌面端支持 `←`/`→` 切题、`A–E` 选答、`Space` 显隐解析、`M` 标记；手机端支持左右轻滑切题。

## 项目结构

```text
offline-quiz-template/
├── .gitignore
├── LICENSE
├── README.md
├── docs/
│   └── GUIDE.md                  # 完整填充、Schema 与前端渲染规范
├── examples/
│   └── sample-quiz.json          # 覆盖全部 5 种题型的通用示例题库
├── schemas/
│   └── quiz-data.schema.json     # window.QUIZ_DATA JSON Schema
├── scripts/
│   └── build_quiz.py             # 题库校验与单文件 HTML 构建脚本（纯标准库）
└── templates/
    └── quiz-template.html        # 已剥离具体科目与题目的空白模板
```

## 快速开始

环境要求：Python 3.9+（可选 Node.js，用于 `--check-js` 语法校验）。

```bash
python scripts/build_quiz.py \
  --input examples/sample-quiz.json \
  --output dist/sample-quiz.html \
  --title "示例课程" \
  --storage-key "sample_quiz_state_v1" \
  --check-js
```

生成后直接双击 `dist/sample-quiz.html` 即可开始离线刷题。

制作新课程题库时，只需按 [`schemas/quiz-data.schema.json`](schemas/quiz-data.schema.json) 与 [`docs/GUIDE.md`](docs/GUIDE.md) 准备 JSON，替换 `--input`、`--output`、`--title` 和唯一的 `--storage-key` 即可。

## 许可证

[MIT](LICENSE)
