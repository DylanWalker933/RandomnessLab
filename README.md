<p align="center">
  <img src="assets/icon.png" width="128" alt="RandomnessLab icon">
</p>

<h1 align="center">RandomnessLab</h1>

<p align="center">
  <strong>随机数随机性检测平台 · Windows x64</strong><br>
  面向随机数发生器研究、测试与报告的离线桌面工具
</p>

<p align="center">
  <img alt="Version" src="https://img.shields.io/badge/version-v2.1.0-087d6d?style=flat-square">
  <img alt="Windows x64" src="https://img.shields.io/badge/platform-Windows%20x64-214b62?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Tauri" src="https://img.shields.io/badge/Tauri-2-2f9e73?style=flat-square">
</p>

---

## 目录

- [项目简介](#项目简介)
- [核心能力](#核心能力)
- [生成实验室](#生成实验室)
- [检测标准](#检测标准)
- [界面与国际化](#界面与国际化)
- [多语种报告](#多语种报告)
- [快速使用](#快速使用)
- [输入格式](#输入格式)
- [批量运行](#批量运行)
- [从源码构建](#从源码构建)
- [项目结构](#项目结构)
- [数据、哈希与缓存](#数据哈希与缓存)
- [测试与验证](#测试与验证)
- [已知边界](#已知边界)
- [参考资料](#参考资料)

## 项目简介

RandomnessLab 是一个运行在 Windows x64 上的离线随机性检测工具。程序将输入文件按固定比特长度切分为独立样本，并行执行 NIST、国密和 BSI 检测项，并提供交互式结果浏览、HTML 报告、Word 摘要与逐样本 CSV 明细。

平台面向实验分析和可追溯复现：输入文件、样本哈希、检测参数、实现版本与最终判定均会进入报告和缓存体系。

```mermaid
flowchart LR
    A[导入文件或生成数据集] --> B[格式解析与快照]
    B --> T[可选的文件级 T0 预检]
    T --> G
    B --> C[固定长度切分]
    C --> D[并行检测引擎]
    D --> E[NIST / GM/T / BSI]
    E --> F[SQLite 结果缓存]
    F --> G[界面汇总与明细]
    F --> H[HTML 报告]
    F --> I[Word + CSV]
```

## 核心能力

v2 使用 Tauri 2 桌面窗口和 Vue 3 界面。Rust 启动本地 Python 引擎，原始数据在本机处理。工作台显示历史任务和样本数。数据集管理支持拖放、命名、分组、备注、比特比例及文件头预览。结果分析提供 P 值分布、逐项通过率、散点、数据集对比和热力图。历史记录支持筛选、对比批次、复用配置和重新出报告。

散点图显示前 4,000 个有效 P 值，热力图显示前 100 个样本。表格和报告保留完整结果。子项通过率按可判定的指标计算，每个指标各计一次。批量判定另按标准计算。

| 能力 | 说明 |
| --- | --- |
| 三套检测体系 | NIST SP 800-22、GM/T 0005—2012、BSI AIS 20/31 v2.35 草案，共 33 项。 |
| 并行执行 | 按样本调度多个工作进程，支持暂停、继续、结束并保留已完成结果。 |
| 可追溯输入 | 记录原始文件 SHA-256、样本 SHA-256、位偏移、有效位长和切分参数。 |
| 结果缓存 | 缓存绑定样本哈希、位长、检测项和实现版本，可在后续运行中复用。 |
| 三语界面 | 中文、English、Français 全局切换，按钮、检测项、状态和提示同步更新。 |
| 多语种报告 | 导出时可独立选择一个、两个或全部三个语种。 |
| 数据集分节 | 多个输入文件分别展示来源、批量结果和逐样本明细。 |
| 报告中心 | 支持封面、数据集筛选、摘要预览和独立 CSV。HTML 提供导览栏，PDF 隐藏导览，Word 按语种分页。 |
| 离线运行 | 需要 WebView2 运行时。便携包包含 Python 和统计库。生成 PDF 还需 Edge 或 Chrome。 |

## 生成实验室

从工作台、数据集管理或随机性检测页打开「生成实验室」。选定来源和比特数后，点击「生成并加入数据集」即可在当前版本的数据目录中创建文件并自动勾选。也可用「选择保存位置」另存为新文件。字节对齐时保存为高位优先的 `.bin`，其他长度保存为精确位数的 `.bits` 文本。移出列表只解除关联。

v2.1.1 支持一次生成 1 至 1,000 个文件。填写「文件数量」后，界面会显示预计总占用空间，批量文件会放在同一个带批次编号的目录中。每个文件使用可追溯的派生种子，第一份使用界面中填写的种子。

| 来源 | 参数与用途 |
| --- | --- |
| 系统随机源 | Python `secrets.token_bytes`。每次重新取样，请保留文件以便复测。 |
| SHA-256 计数器 | 依次计算 UTF-8 种子与从 0 开始的 8 字节大端计数器拼接后的 SHA-256，截取前 N 位。 |
| NIST STS 2.1.2 LCG | 默认种子 23482349。接受 1 到 2147483646 的十进制整数。 |
| NIST STS 2.1.2 SHA-1 | 默认采用 STS 源码中的 XKEY，接受 40 个十六进制字符。 |
| NIST 固定参考样本 | π、e、√2、√3、data.sha1、data.bad_rng。仅截取指定前缀，不循环填充。复核附录示例时取前 1,000,000 位。 |

两种 STS 生成器用于复现实验。固定样本不会提供新熵，`data.sha1` 和默认 SHA-1 生成器是两个独立数据源。系统源和计数器单次最多 1 亿位，STS 生成器最多 2,000 万位。界面显示各参考样本的实际长度上限。

实验种子会随来源写入本地历史和报告，请只用公开测试值。检测时重新校验文件 SHA-256 和有效位数，若被外部改写，请移出后重新导入。手动重新导入的文件按普通导入记录。直接复用历史任务可保留原生成参数。

## 检测标准

勾选 **BSI AIS 31 T0 不相交性预检（2011）** 可在逐样本检测前对每份文件独立筛查。点「仅选 T0」可清空逐样本选项，再点「开始检测」。按连续比特流读取前 3,145,728 位，分为 65,536 个互不重叠的 48 位块。重复块数等于块数减去不同块数，有重复则未通过，长度不足则不可判定。每份文件从头独立计算，试跑、切分长度和丢弃尾段均不影响预检。

此项对应 Killmann 与 Schindler 于 2011 年 9 月 18 日发布的 AIS 20/31 技术附件 v2.0 第 189、208–209 段中的 T0，按单比特输入处理。仅覆盖 Procedure A 的第一步，不含完整复测及认证流程。T0 不会阻断其他检测，其结果在分析和报告中独立列出。以下为原有 33 项逐样本检测。

| 检测集 | 实现与判定口径 |
| --- | --- |
| **NIST SP 800-22 Rev. 1a** | 共 15 项，采用 STS 2.1.2 默认参数。保留 148 个非重叠模板、正反向累加和、Serial 的两个 P 值及随机游走各状态结果。单样本默认 α = 0.01；等长样本至少有 55 个有效 P 值时判断通过率和均匀性，均匀性阈值为 0.0001。 |
| **GM/T 0005—2012** | 共 15 项，按第 4 章及附录参数实现。扑克 m = 4、8，重叠子序列 m = 2、5，二元推导 k = 3、7，自相关 d = 1、2、8、16。α 固定为 0.01；第 5.4 节批量口径使用至少 1,000 个有效百万比特样本。 |
| **BSI AIS 20/31 v2.35 草案** | 选用 §4.6 的原始随机数黑盒 T_RRN、内部随机数黑盒 T_IRN 和 Coron T5。黑盒项使用固定阈值，Coron 在均匀 IID 假设下给出 P 值。设备认证还需区分随机源模型、数据来源、采样环境和复测流程。 |

> BSI 草案 §4.6.3 的 T_IRN(2) 列出了互相不一致的频数常数。本实现按通用扑克公式 (4.185) 对 5,000 个四比特组使用期望频数 312.5，采用该条所列阈值 `[1.03, 57.4]`。

## 界面与国际化

- 页面顶部为统一导航区：语言选择居左、平台名称居中、版本号居右。
- 全局语言可在 **中文 / English / Français** 之间即时切换。
- 检测项名称、页签、按钮、状态、校验提示和结果表头均使用当前界面语言。
- 三个标准分栏排列，长标签可以自动换行。
- 所有检测项和报告语种使用标准“✓”复选框。

## 多语种报告

在报告中心可独立勾选语种。只选择部分数据集时将重新计算汇总和判定。支持以下组合。

- 中文单语种报告
- English 单语种报告
- Rapport en français 单语种报告
- 任意两个语种组成的双语种报告
- 中文、英文、法文三语种完整报告

### HTML

HTML 报告采用左侧固定导览栏与右侧内容卡片布局：

- 显示软件版本、生成时间、文件数、样本数、检测项数、运行模式和状态。
- 提供中文、English、Français 跳转按钮。
- 按语种列出运行信息、数据来源、检测配置、批量结果与逐样本明细入口。
- 多个输入文件分别成节，左侧导览可直接跳转到 D1、D2 等数据集。
- 表格使用独立横向滚动、固定表头和隔行底色，避免宽表撑乱页面。
- 未通过检测使用低饱和度底色和细微侧边标记，便于观察但不会过度抢眼。
- 打印时会自动隐藏导览栏并切换为纵向 A4 排版。

### PDF

HTML 和 PDF 使用同一套报告内容和样式。导出时可选择：

- HTML 报告
- PDF 报告
- HTML + PDF 报告
- Word 摘要 + CSV

PDF 与 Word 页面统一设置为 **纵向 A4 210 × 297 mm**。
大批量 PDF 会按完整表格行分段渲染，再自动合并并校验。报告中心会显示整理内容、PDF 分段渲染和合并校验的进度。

### Word 与 CSV

- 多语种 Word 报告按语种自动分页分节。
- 每个已选语种生成一份独立明细 CSV，例如 `report.zh.csv`、`report.en.csv`、`report.fr.csv`。

## 快速使用

1. 完整解压 Windows x64 便携 ZIP，保留同级 `engine` 目录，双击 `RandomnessLab.exe`。也可以运行安装程序。
2. 在页面顶部选择界面语言。
3. 导入一个或多个样本文件，或在「生成实验室」创建数据集。
4. 在“随机性检测”中勾选 NIST、国密和 BSI 检测项。
5. 设置每段比特数和并行进程数，点击“开始检测”。可勾选“仅试跑前 10 个样本”快速验证流程。
6. 查看“批量汇总”和“逐样本明细”。
7. 点击“导出报告”，选择数据集和语种，再选择 HTML、PDF、HTML + PDF、Word 或 CSV。

> [!TIP]
> 首次启动后等待“引擎就绪”。重复检测同样数据时，程序会优先复用已提交的缓存结果。

## 输入格式

| 格式 | 扩展名或模式 | 读取方式 |
| --- | --- | --- |
| 自动识别 | 根据扩展名 | `.txt`、`.bits`、`.ascii`、`.01` 按 01 文本；`.hex`、`.hexdump` 按十六进制；其余按原始二进制。 |
| 原始二进制 | `raw` | 每字节按高位到低位读取。 |
| 01 文本 | `bits` | 仅允许 `0`、`1` 和空白字符。 |
| 十六进制文本 | `hex` | 仅允许 `0–9`、`A–F` 和空白字符。 |

文件之间独立切分。末段不足目标长度时可选择保留，并在报告中记录丢弃或保留的尾部位数。

## 批量运行

```powershell
Start-Process -FilePath .\RandomnessLab.exe -Wait -ArgumentList `
  '--batch input.bin --standard all --languages zh,en,fr --output report.html'
```

常用参数：

| 参数 | 说明 |
| --- | --- |
| `--standard nist` | 仅执行 NIST。可选 `gm`、`bsi`、`all`（33 项）或 `t0`（仅文件预检）。 |
| `--t0` | 为所选逐样本检测附加文件级 T0，CSV 每份文件单独增加一条预检结果。 |
| `--languages zh,en,fr` | 指定一个或多个报告语种。 |
| `--language zh` | 未使用 `--languages` 时指定单一语种。 |
| `--bits 1000000` | 设置每段比特数。 |
| `--workers 4` | 设置并行进程数。 |
| `--keep-tail` | 保留不足一段的尾部。 |
| `--output report.html` | 输出 HTML、PDF 或 DOCX。 |
| `--report-format html` | 可选 `html`、`pdf`、`html_pdf`、`csv` 或 `docx`。 |

## 从源码构建

Windows x64 开发环境需要 PowerShell 7.4+、Python 3.14、Node.js 24、Rust MSVC、Visual C++ Build Tools、Windows SDK 和 WebView2。首次安装依赖和获取 NSIS 工具需要联网。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd ci
.\tools\desktop.ps1 -Python .\.venv\Scripts\python.exe -Installer
```

从 `src-tauri/tauri.conf.json` 读取版本号。桌面程序位于 `src-tauri/target/release/`，便携分发需要一起复制 `RandomnessLab.exe` 和 `engine/`。安装程序位于 `bundle/nsis/`。详见 [工作区说明](WORKSPACE.md)。

## 项目结构

| 路径 | 职责 |
| --- | --- |
| `src/` | Vue、TypeScript、Tailwind CSS 和 ECharts 界面。 |
| `src-tauri/` | Rust 主程序、子进程通信和安装包配置。 |
| `sidecar.py`、`rnglab/desktop.py` | Python 引擎入口、任务控制、数据查询和报告导出。 |
| `main.py`、`rnglab/gui.py` | 保留的 Python 批量入口和旧版 Tk 界面。 |
| `rnglab/engine.py` | 样本调度、并行执行、SQLite 存储与缓存。 |
| `rnglab/inputs.py` | 输入读取、格式校验、SHA-256 与位级切分。 |
| `rnglab/nist.py` | NIST SP 800-22 检测实现。 |
| `rnglab/gm.py` | GM/T 0005—2012 检测实现。 |
| `rnglab/bsi.py` | AIS 31 T0 和 BSI AIS 20/31 草案检测。 |
| `rnglab/generate.py` | Python 生成器和 STS 离线参考样本读取。 |
| `rnglab/report.py` | HTML、Word 和 CSV 报告渲染。 |
| `rnglab/i18n.py` | 三语界面文案。 |
| `tests/` | 输入、算法、缓存和三语报告测试。 |
| `assets/` | 程序图标与界面资源。 |

## 数据、哈希与缓存

- 原始文件使用 SHA-256 识别和追溯。
- 样本 SHA-256 对 MSB 优先打包、末字节补零后的内容计算，并单独记录有效位长。
- 缓存键包含实现版本、样本哈希、位长和检测项。
- 暂停在样本粒度生效；已经提交的结果会保留，重新运行时可复用。
- 运行数据按版本保存在 `%LOCALAPPDATA%\RandomnessLab\v<版本>\results.sqlite3`。数据集列表和备注保存在本机 WebView2 数据中，移出列表不会删除原文件。
- v2.1.0 首次建库时依次查找 v2.0.2、v2.0.1、v2.0.0，只读复制首个已有数据库中的已结束任务和样本。各版本的后续记录独立保存。生成文件默认在本版数据库旁的 `generated` 子目录。

## 测试与验证

```powershell
python -m unittest discover -v
```

当前测试覆盖：

- 输入格式与跨字节边界切分。
- 33 项算法的基本性质和已知值。
- 两种 STS 生成器默认种子各 100 万位与原 C 版对照，六组参考数据的长度、T0 边界、来源校验、历史与三语导出。
- 暂停、恢复、缓存与重复运行。
- 中文、英文、法文报告生成。
- 单语种、双语种和三语种报告结构。
- 多数据集分节与未通过项标记。
- 程序图标资源完整性。

额外验证：

- 与 NIST STS 2.1.2 对首 1,000,000 比特执行全部检测；15 项共 188 个 P 值的最大绝对差为 `4.81601e-7`。
- v2 和 v1.1.2 在 5 组百万比特样本、33 个检测项上的 1,057 条指标及批量汇总一致。对照工具位于 `tools/compare_versions.py`。
- 国密与 BSI 已运行固定序列及全量批次。

## 已知边界

- 当前正式构建目标为 Windows x64。
- BSI 项属于离线实验评估，不等同于设备认证结论。
- 批量通过判定依赖样本数量、样本长度和标准规定的统计前提。
- 统计“通过”仅表示当前检验未拒绝相应假设，不代表随机源在所有场景下安全。
- 报告包含输入路径和哈希。对外转发前应按需检查路径等环境信息。

## 参考资料

- [NIST SP 800-22: Statistical Test Suite](https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software)
- [AIS 20/31 v2.0（2011），第 44 页 T0 和第 54 页 Procedure A](https://cosec.bit.uni-bonn.de/fileadmin/user_upload/teaching/15ss/15ss-taoc/01_AIS31_Functionality_classes_for_random_number_generators.pdf#page=44)
- [NIST STS Windows 操作示例](https://blog.csdn.net/weixin_45224507/article/details/135553468)
- [GM/T 0005—2012 标准扫描件所在仓库](https://github.com/zhebinhu/randomnessTests)
- [BSI AIS 20/31 v2.35 草案](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Certification/Interpretations/AIS_31_Functionality_classes_for_random_number_generators_e.pdf?__blob=publicationFile&v=1)
