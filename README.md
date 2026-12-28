# OS Scheduling Lab

**操作系统原理课内实践 · 题目一：进程调度策略的比较与验证**

一个零依赖的单页 Web 实验台，用于对照 **FCFS、非抢占 SJF 和 RR** 三种 CPU 调度策略。页面支持修改进程表、切换算法与时间片、查看甘特图式时间轨迹与逐进程指标，并用同一组输入比较四种方案。

- **在线演示**：<https://anno363.github.io/os-process-scheduling-lab/>
- **GitHub 仓库**：<https://github.com/anno363/os-process-scheduling-lab>

![实验台界面](docs/screenshot-demo.png)

- 实验台入口：[`index.html`](index.html)
- 实验报告：[`docs/实验报告.md`](docs/实验报告.md)（另附 [`Word 版`](docs/实验报告.docx) 与 [`PDF 版`](docs/实验报告.pdf)）
- 演示幻灯片：[`docs/演示幻灯片.pptx`](docs/演示幻灯片.pptx)
- 演示讲稿：[`docs/演示讲稿.md`](docs/演示讲稿.md)
- 人工推演：[`docs/人工推演.md`](docs/人工推演.md)
- 指标取舍案例：[`docs/指标取舍案例.md`](docs/指标取舍案例.md)
- 项目分工表：[`docs/项目分工表.docx`](docs/项目分工表.docx)
- 提交清单：[`docs/提交清单.md`](docs/提交清单.md)

> 当前仓库是可直接运行的课程项目，不依赖任何 npm 包或前端框架。建议通过本地 HTTP 服务打开页面，而不是直接双击 `index.html`。

---

## 1. 项目目标

任务书提出的核心问题是：

> 一种调度算法的平均等待时间较短，是否意味着每个进程都能得到更好的服务？时间片变化会怎样影响首次响应和完成时间？

本项目把这个问题拆成三层可验证的工作：

1. **统一模型**：单 CPU、离散时间、无 I/O、无切换开销；每例 3—6 个进程；到达时间为非负整数，执行时间和时间片为正整数。
2. **统一规则**：三种算法使用同一份输入、同一套指标和明确的平局/事件顺序，避免“实现差异”被误认为“算法差异”。
3. **统一证据**：网页演示、人工推演、独立 Python 参考实现、自动化校验和指标取舍反例相互对应。

## 2. 快速开始

### 本地运行

在项目根目录执行：

```bash
python -m http.server 8000
```

然后打开 <http://127.0.0.1:8000/>。

也可以使用其他静态服务器，例如：

```bash
npx serve .
```

页面通过 `fetch("data/cases.json")` 读取内置案例；如果直接双击 `index.html`，浏览器的 `file://` 安全策略可能阻止读取 JSON，因此请使用 HTTP 服务。

### 运行验证

```bash
# 1) 由独立 Python 参考实现生成 16 组对照结果
python scripts/reference.py --cases data/cases.json --output data/reference-results.json

# 2) 用 Node 校验 JavaScript 内核、规则边界和指标取舍反例
node scripts/verify_all.js
```

当前版本应输出：

```text
Wrote 16 reference results to data/reference-results.json
All checks passed: 950 assertions across 4 cases.
```

> 验证脚本只使用 Node.js 内置模块，不需要 `npm install`。`data/reference-results.json` 是独立 Python 实现生成的对照基线，已随仓库提交。

## 3. 页面功能

![实验台与运行结果](docs/screenshot-demo-section.png)

### 3.1 实验台

- 支持直接编辑进程表：进程名、到达时间、执行时间。
- 每例限制 3—6 个进程；支持添加和删除。
- 可切换 FCFS、非抢占 SJF、RR。
- RR 可设置任意正整数时间片。
- 内置四组案例：同时到达、长短任务混合、任务错时到达、指标取舍反例。
- 运行后显示：
  - 平均等待时间、最大等待时间；
  - 平均响应时间、平均周转时间；
  - CPU 利用率与时间轨迹片段数；
  - 甘特图式时间轨迹；
  - 逐进程首次运行、完成、响应、周转、等待时间。

### 3.2 同输入对比

点击“生成对比”后，同一组进程会分别运行：

- FCFS
- 非抢占 SJF
- RR，时间片 q1
- RR，时间片 q2

对比区显示平均等待/最大等待条形图、汇总表、逐进程等待时间矩阵，并自动指出“平均等待最优的方案中，哪些进程的等待时间反而高于其他方案”。

### 3.3 重置与保存

- “重置”恢复当前案例的默认进程表和 FCFS 算法。
- “保存输入”导出包含进程表、算法、时间片的 JSON。
- “保存结果”导出包含输入和完整结果（逐进程指标、时间片段、汇总）的 JSON。

## 4. 统一规则

| 项目 | 约定 |
| --- | --- |
| 时间模型 | 单 CPU、离散整数时间、无 I/O、无切换开销 |
| 进程数 | 每例 3—6 个 |
| 到达时间 | 非负整数 |
| 执行时间 | 正整数 |
| RR 时间片 | 正整数 |
| FCFS 平局 | 到达时间相同，按输入顺序 |
| SJF 平局 | 执行时间相同，按到达时间；仍相同，按输入顺序 |
| RR 同刻事件 | 时间片到期与新进程到达同时发生：**新进程先入队，当前进程再回队尾** |
| RR 边界 | 当前进程恰好在时间片边界完成时，不再放回就绪队列 |
| 非抢占 | 新进程到达不会中断正在运行的进程 |

这些规则在 `scheduler.js`、`scripts/reference.py`、`docs/人工推演.md` 中保持同一语义；`scripts/verify_all.js` 对边界行为有专门断言。

## 5. 指标定义

对每个进程：

- **首次运行时间** `firstStart`：第一次获得 CPU 的时刻。
- **完成时间** `completion`：执行完最后一个时间单位的时刻。
- **响应时间** `response = firstStart − arrival`。
- **周转时间** `turnaround = completion − arrival`。
- **等待时间** `waiting = turnaround − burst`。

汇总指标包括：

- 平均等待时间 `averageWaiting`
- 最大等待时间 `maxWaiting`
- 平均响应时间 `averageResponse`
- 平均周转时间 `averageTurnaround`
- CPU 利用率 `busyTime / totalTime`
- 调度片段数 `dispatchCount`

## 6. 内置案例与实验结果

以下数值格式为 **平均等待 / 最大等待**，由当前 JavaScript 内核计算，并与独立 Python 参考实现逐项核对。

| 案例 | FCFS | SJF | RR(q1) | RR(q2) |
| --- | --- | --- | --- | --- |
| 同时到达（4 进程） | 7.25 / 16 | 4.25 / 10 | q=2：8.25 / 10 | q=3：7.5 / 10 |
| 长短任务混合（5 进程） | 9 / 14 | 3.8 / 13 | q=2：8.2 / 13 | q=3：9 / 13 |
| 任务错时到达（5 进程） | 2.4 / 5 | 2.2 / 7 | q=2：2.6 / 7 | q=3：3 / 8 |
| 指标取舍反例（3 进程） | 7 / 11 | 1.33 / 3 | q=1：2.33 / 3 | q=2：2.67 / 3 |

几个可直接观察到的结论：

1. **SJF 往往降低平均等待，但不保证每个进程更好。** 在“指标取舍反例”中，SJF 把平均等待从 7 降到 1.33，但长进程 P1 的等待从 0 升到 3。
2. **RR 缩短响应时间，但可能增加平均等待与调度片段数。** 同时到达案例中，RR(q=2) 的平均响应为 3，优于 FCFS 的 7.25；但平均等待为 8.25，高于 FCFS 的 7.25，且产生 10 个片段。
3. **时间片变小的收益不是单调的。** 在该同时到达案例中，q 从 3 减到 2，平均响应从 4.5 降到 3，但平均等待从 7.5 升到 8.25；时间片过小会增加切换与调度开销（本模型未计入切换开销）。
4. **有限案例不能证明普遍最优。** 结论必须连同输入、规则和前提一起陈述。

更完整的数据、人工推演和限定条件见 [`docs/实验报告.md`](docs/实验报告.md)。

## 7. 独立核对与测试

项目包含三层核对：

1. **网页/Node 内核**：`scheduler.js`。
2. **独立 Python 参考实现**：`scripts/reference.py`，不使用项目内 JavaScript。
3. **手算**：`docs/人工推演.md`，对同时到达案例的 FCFS 与 RR(q=2) 逐项计算。

自动校验覆盖：

- 四个案例的 FCFS、SJF、RR 两个时间片，共 16 组结果；
- 逐进程指标、时间片段、汇总指标与 Python 参考实现一致；
- FCFS 到达相同按输入顺序；
- SJF 执行时间相同按到达时间/输入顺序；
- RR 同刻“新到达优先于到期进程”；
- RR 在时间片边界恰好完成时不再入队；
- CPU 空闲区间；
- 指标取舍反例；
- 输入校验与时间不变量。

## 8. 项目结构

```text
os-scheduling-lab/
├── index.html                  # 实验台页面
├── styles.css                  # 页面样式与响应式布局
├── scheduler.js                # 调度内核（可在浏览器与 Node 中运行）
├── app.js                      # 页面交互、渲染、保存与对比
├── package.json                # 可选脚本（无第三方依赖）
├── data/
│   ├── cases.json              # 四组内置案例与规则
│   └── reference-results.json  # 独立 Python 参考实现生成的对照基线
├── scripts/
│   ├── reference.py            # 独立参考实现
│   ├── verify_all.js           # Node 交叉核对与边界测试
│   ├── make_report_docx.py     # 报告 Word 生成脚本（需 python-docx）
│   └── make_presentation.py    # 可选的幻灯片生成脚本（需 python-pptx）
├── docs/
│   ├── 实验报告.md
│   ├── 实验报告.docx
│   ├── 实验报告.pdf
│   ├── 人工推演.md
│   ├── 指标取舍案例.md
│   ├── 模型交互记录.md
│   ├── 个人分析模板.md
│   ├── 演示讲稿.md
│   ├── 演示幻灯片.pptx
│   ├── 提交清单.md
│   ├── 项目分工表.docx
│   ├── screenshot-demo.png
│   └── screenshot-demo-section.png
├── individual/                 # 个人分析目录（提交前放入六份个人分析）
├── .github/workflows/ci.yml    # GitHub Actions 自动验证
├── .gitignore
└── README.md
```

## 9. 推送到 GitHub 并部署

### 9.1 创建空的 GitHub 仓库

在 GitHub 页面右上角 **New repository**，仓库名建议：

```text
os-process-scheduling-lab
```

只创建空仓库，不要勾选 “Add a README” 或 “Add .gitignore”（本项目已经包含这些文件）。

### 9.2 推送本地提交

本地仓库已经初始化并完成提交。在项目目录执行：

```bash
git remote add origin https://github.com/<github-username>/os-process-scheduling-lab.git
git push -u origin main
```

如果远程已存在，使用 `git remote set-url origin ...` 修改地址。推送后 GitHub Actions 会自动运行 `scripts/verify_all.js`。

### 9.3 开启 GitHub Pages

1. 进入 **Settings → Pages**。
2. Source 选择 **Deploy from a branch**，分支选 `main`，目录选 `/ (root)`。
3. 保存后等待 GitHub Pages 构建完成。

页面是纯静态的，不需要构建步骤。当前仓库的部署地址为：

```text
https://anno363.github.io/os-process-scheduling-lab/
```

如果把仓库改名，请同步更新本节与页面中的仓库信息。

## 10. 课程提交前需要补齐的材料

仓库已包含代码、测试、报告、实验数据、人工推演和演示材料。根据任务书要求，提交前还需要项目组补充以下**人工材料**：

- [ ] 组号、六位成员姓名与学号（替换分工表中的“姓名”占位）。
- [ ] 六份个人分析（每人 0.5—1 页，放入 `individual/`）。
- [ ] 3—5 段真实模型交互的原始问答、截图或链接；`docs/模型交互记录.md` 已给出结构化整理框架。
- [ ] 实际演示 URL（GitHub Pages 或 Cloudflare Pages）。
- [ ] 最终提交版本的 commit SHA。
- [ ] 按任务书统一命名规则生成 ZIP：`组号_题号_张三-李四-王五-赵六-钱七_实践项目.zip`。

> 本项目不伪造学生个人判断或原始对话截图。技术实现和实验数据可复现；个人分析与真实模型交互记录需要由每位成员根据实际过程填写。

## 11. 评分维度对照

| 评分维度 | 本项目对应材料 |
| --- | --- |
| 原理与模型（20） | 统一模型、平局规则、RR 同刻事件规则、指标定义；`docs/实验报告.md` 第 2—3 节 |
| 实验与演示（30） | Web 实验台、四组案例、RR 两个时间片、逐进程指标、人工推演与独立核对；`index.html`、`docs/人工推演.md` |
| 大模型使用（20） | 模型交互记录、模型建议与证据的关联、采纳/修改/拒绝判断；`docs/模型交互记录.md` |
| 个人考核（30） | 个人分析模板、现场验收问题、每人可核对的证据位置；`docs/个人分析模板.md`、`individual/` |

---

**课程**：操作系统原理  
**题目**：题目一 · 进程调度策略的比较与验证  
**技术栈**：原生 HTML / CSS / JavaScript + Python 参考实现 + Node 校验
