<p align="center">
  <img src="assets/icon.png" width="128" alt="RandomnessLab icon">
</p>

<h1 align="center">RandomnessLab</h1>

<p align="center">
  <strong>随机数随机性检测平台 · Windows x64</strong><br>
  面向随机数发生器研究、测试与报告的离线桌面工具
</p>

<p align="center">
  <img alt="Version" src="https://img.shields.io/badge/version-v1.1.2-087d6d?style=flat-square">
  <img alt="Windows x64" src="https://img.shields.io/badge/platform-Windows%20x64-214b62?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-6%20passed-2f9e73?style=flat-square">
</p>

---

## 目录

- [项目简介](#项目简介)
- [核心能力](#核心能力)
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
    A[原始文件] --> B[格式解析与快照]
    B --> C[固定长度切分]
    C --> D[并行检测引擎]
    D --> E[NIST / GM/T / BSI]
    E --> F[SQLite 结果缓存]
    F --> G[界面汇总与明细]
    F --> H[HTML 报告]
    F --> I[Word + CSV]
```

## 核心能力

| 能力 | 说明 |
| --- | --- |
| 三套检测体系 | NIST SP 800-22、GM/T 0005—2012、BSI AIS 20/31 v2.35 草案，共 33 项。 |
| 并行执行 | 按样本调度多个工作进程，支持暂停、继续、结束并保留已完成结果。 |
| 可追溯输入 | 记录原始文件 SHA-256、样本 SHA-256、位偏移、有效位长和切分参数。 |
| 结果缓存 | 缓存绑定样本哈希、位长、检测项和实现版本，可在后续运行中复用。 |
| 三语界面 | 中文、English、Français 全局切换，按钮、检测项、状态和提示同步更新。 |
| 多语种报告 | 导出时可独立选择一个、两个或全部三个语种。 |
| 数据集分节 | 多个输入文件分别展示来源、批量结果和逐样本明细。 |
| 完整报告 | HTML/PDF 包含导览栏、全部汇总和逐样本明细；Word 按语种分节。 |
| 离线运行 | Python、统计库和运行依赖随便携 EXE 打包，不依赖联网。 |

## 检测标准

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
- 中文模式使用三列检测项布局；英文和法文模式自动调整为两列，避免长标签截断。
- 所有检测项和报告语种使用标准“✓”复选框。

## 多语种报告

导出报告时会先打开语言选择窗口，可生成：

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
- 打印时会自动隐藏导览栏并切换为横向 A4 排版。

### PDF

HTML 和 PDF 使用同一套报告内容和样式。导出时可选择：

- HTML 报告
- PDF 报告
- HTML + PDF 报告
- Word 摘要 + CSV

PDF 与 Word 页面统一设置为 **A4 横向 297 × 210 mm**，以容纳批量结果和逐样本宽表。

### Word 与 CSV

- 多语种 Word 报告按语种自动分页分节。
- 每个已选语种生成一份独立明细 CSV，例如 `report.zh.csv`、`report.en.csv`、`report.fr.csv`。

## 快速使用

1. 解压 Windows x64 便携 ZIP，双击 `RandomnessLab.exe`。
2. 在页面顶部选择界面语言。
3. 导入一个或多个样本文件，设置输入格式、每段比特数和并行进程数。
4. 在 NIST、国密和 BSI 页签中勾选需要执行的检测项。
5. 点击“开始检测”。可先勾选“仅预检前 10 个样本”快速验证流程。
6. 查看“批量汇总”和“逐样本明细”。
7. 点击“导出报告”，勾选目标语种，再选择 HTML、PDF、HTML + PDF 或 Word 格式。

> [!TIP]
> 首次启动时需要解包运行依赖，窗口可能稍后出现。后续重复检测同样数据时，程序会优先复用已提交的缓存结果。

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
| `--standard nist` | 仅执行 NIST。可选 `gm`、`bsi` 或 `all`。 |
| `--languages zh,en,fr` | 指定一个或多个报告语种。 |
| `--language zh` | 未使用 `--languages` 时指定单一语种。 |
| `--bits 1000000` | 设置每段比特数。 |
| `--workers 4` | 设置并行进程数。 |
| `--keep-tail` | 保留不足一段的尾部。 |
| `--output report.html` | 输出 HTML、PDF 或 DOCX。 |
| `--report-format html` | 可选 `html`、`pdf`、`html_pdf` 或 `docx`。 |

## 从源码构建

环境要求：Windows x64、Python 3.14。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\build.ps1
```

构建脚本会：

1. 从 `rnglab/catalog.py` 读取版本号。
2. 使用临时 Python 环境安装固定依赖。
3. 将品牌图标嵌入 EXE，并把图标资源打包进单文件程序。
4. 生成 PyInstaller 中间文件、EXE 和便携 ZIP。

产物目录：

```text
artifacts/
└── v<版本>/
    ├── build/
    ├── RandomnessLab.spec
    └── dist/
        ├── RandomnessLab.exe
        └── RandomnessLab-v<版本>.zip
```

也可显式指定版本：

```powershell
.\build.ps1 -Version 1.1.2
```

## 项目结构

| 路径 | 职责 |
| --- | --- |
| `main.py` | GUI 与批量模式入口。 |
| `rnglab/gui.py` | 主界面、语言切换、结果展示和导出交互。 |
| `rnglab/engine.py` | 样本调度、并行执行、SQLite 存储与缓存。 |
| `rnglab/inputs.py` | 输入读取、格式校验、SHA-256 与位级切分。 |
| `rnglab/nist.py` | NIST SP 800-22 检测实现。 |
| `rnglab/gm.py` | GM/T 0005—2012 检测实现。 |
| `rnglab/bsi.py` | BSI AIS 20/31 草案检测实现。 |
| `rnglab/report.py` | HTML、Word 和 CSV 报告渲染。 |
| `rnglab/i18n.py` | 三语界面文案。 |
| `tests/` | 输入、算法、缓存和三语报告测试。 |
| `assets/` | 程序图标与界面资源。 |

## 数据、哈希与缓存

- 原始文件使用 SHA-256 识别和追溯。
- 样本 SHA-256 对 MSB 优先打包、末字节补零后的内容计算，并单独记录有效位长。
- 缓存键包含实现版本、样本哈希、位长和检测项。
- 暂停在样本粒度生效；已经提交的结果会保留，重新运行时可复用。
- 运行数据默认保存在 `%LOCALAPPDATA%\RandomnessLab`。

## 测试与验证

```powershell
python -m unittest discover -v
```

当前测试覆盖：

- 输入格式与跨字节边界切分。
- 33 项算法的基本性质和已知值。
- 暂停、恢复、缓存与重复运行。
- 中文、英文、法文报告生成。
- 单语种、双语种和三语种报告结构。
- 多数据集分节与未通过项标记。
- 程序图标资源完整性。

额外验证：

- 与 NIST STS 2.1.2 对首 1,000,000 比特执行全部检测；15 项共 188 个 P 值的最大绝对差为 `4.81601e-7`。
- Windows 11 x64 从发布 ZIP 解压，以 6 个进程运行全部 33 项；1,000 段百万比特样本总耗时约 115 秒。
- 国密与 BSI 已运行固定序列及全量批次。

## 已知边界

- 当前正式构建目标为 Windows x64。
- BSI 项属于离线实验评估，不等同于设备认证结论。
- 批量通过判定依赖样本数量、样本长度和标准规定的统计前提。
- 统计“通过”仅表示当前检验未拒绝相应假设，不代表随机源在所有场景下安全。
- 报告包含输入路径和哈希。对外转发前应按需检查路径等环境信息。

## 参考资料

- [NIST SP 800-22: Statistical Test Suite](https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software)
- [NIST STS Windows 操作示例](https://blog.csdn.net/weixin_45224507/article/details/135553468)
- [GM/T 0005—2012 标准扫描件所在仓库](https://github.com/zhebinhu/randomnessTests)
- [BSI AIS 20/31 v2.35 草案](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Certification/Interpretations/AIS_31_Functionality_classes_for_random_number_generators_e.pdf?__blob=publicationFile&v=1)
