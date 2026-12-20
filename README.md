<p align="center">
  <img src="assets/icon.png" width="96" alt="RandomnessLab">
</p>

<h1 align="center">RandomnessLab</h1>

<p align="center">
  <strong>随机数随机性检测平台 · Windows x64</strong><br>
  在本机生成或导入比特序列，比较多个数据集，导出中文、英语和法语报告。
</p>

<p align="center">
  <a href="https://github.com/DylanWalker933/RandomnessLab/releases/tag/v2.1.1"><img alt="v2.1.1" src="https://img.shields.io/badge/version-v2.1.1-087d6d?style=flat-square"></a>
  <img alt="Windows x64" src="https://img.shields.io/badge/platform-Windows%20x64-214b62?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&amp;logo=python&amp;logoColor=white">
  <img alt="Tauri 2" src="https://img.shields.io/badge/Tauri-2-2f9e73?style=flat-square">
</p>

<p align="center">
  <a href="https://github.com/DylanWalker933/RandomnessLab/releases/download/v2.1.1/RandomnessLab_2.1.1_x64-setup.exe"><strong>下载安装版 · EXE</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/DylanWalker933/RandomnessLab/releases/download/v2.1.1/RandomnessLab-v2.1.1.zip"><strong>下载便携版 · ZIP</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/DylanWalker933/RandomnessLab/releases/tag/v2.1.1">版本说明与 SHA-256</a>
</p>

安装版按向导操作即可。便携版请**完整解压**，保留同级 `engine` 文件夹，双击 `RandomnessLab.exe`。两个版本均包含 Python 引擎，需要 WebView2 运行时；导出 PDF 还需本机安装 Edge 或 Chrome。

[快速使用](#快速使用) · [生成实验室](#生成实验室) · [检测标准](#检测标准) · [报告导出](#多语种报告) · [命令行](#批量运行) · [源码构建](#从源码构建) · [测试与验证](#测试与验证)

## 快速使用

没有样本文件也能开始。下面的例子会生成三份数据，分别检查每份文件中是否出现重复的 48 位块。

1. 打开 **工作台 → 生成实验室**，选择「系统随机源」。点击 **T0 · 3,145,728**，将「文件数量」设为 **3**。
2. 点击「生成并加入数据集」。三份文件会自动选中，每份为 384 KiB。
3. 进入「随机性检测」，在 **BSI AIS 20/31** 栏顶部点击「仅选 T0」，再点「开始检测」。
4. 在「结果分析」查看每个文件的重复块数和判定。打开「报告中心」，选择所需的数据集、语言和输出格式。

![生成实验室：系统随机源，每份 3,145,728 位，共 3 份](assets/generator-v2.1.1.png)

如果已有数据，可直接把文件或文件夹拖入窗口，按需要选择检测项。逐样本检测默认每段 1,000,000 位，可先试跑前 10 个样本。T0 则对每个文件只执行一次，**不会把几个短文件拼成一个长文件**。

<details>
<summary>English / Français · Quick start / Démarrage rapide</summary>

**English** — Run the Windows x64 installer, or extract the entire ZIP and keep `engine` beside `RandomnessLab.exe`. Select English at the top left. In **Generator lab**, choose **System randomness**, select the T0 length and set **Files** to 3. Generate the files, then choose **Testing → Select T0 only**. Pick report languages independently in **Reports**.

**Français** — Lancez le programme d’installation Windows x64 ou décompressez le ZIP en entier. Gardez `engine` à côté de `RandomnessLab.exe`. Sélectionnez Français en haut à gauche. Dans **Génération**, choisissez **Source système**, la longueur T0 et 3 fichiers. Générez-les, puis choisissez **Tests → Sélectionner T0 seul**. Dans **Rapports**, choisissez les langues indépendamment de celle de l’interface.

</details>

## 核心能力

RandomnessLab 在本机运行，提供 **33 项逐样本检测和 1 项文件级 T0 预检**。可按样本并行检测、暂停或继续，也可以在历史记录中对比批次、复用参数，或为同一次检测重新导出报告。

| 工作环节 | v2.1.1 中的操作 |
| --- | --- |
| 准备数据 | 导入文件或文件夹、检查比特占比与文件头，或用四种生成源批量创建文件。另有六组 NIST 固定参考样本。 |
| 选择检测 | 在 NIST、GM/T、BSI 三列中勾选项目。BSI 栏顶部的 T0 可以单独执行或与逐样本检测一起执行。 |
| 对比结果 | 查看 P 值分布、散点、热力图及各数据集的子项通过率。单击热力图可查看样本明细。 |
| 导出报告 | 选择数据集、语言和格式。进度条显示当前阶段、耗时和 PDF 分段数；长报告自动合并为一份 PDF。 |

![结果分析：对比两个演示数据集的 P 值分布和子项通过率](assets/analysis-v2.1.1.png)

散点图显示前 4,000 个有效 P 值，热力图显示前 100 个样本。完整明细可在表格中翻页查看或导出。子项通过率只统计可判定的指标，不等于批量判定。

## 生成实验室

选择数据来源、每个文件的位数与文件数量，界面会显示预计占用空间。四种生成源均支持一次生成 **1–1,000 个文件**。选「生成并加入数据集」会自动保存；选「选择保存位置」可指定单个文件或批量输出目录。批量生成会创建独立子目录，文件按 `0001`、`0002` 等顺序编号。

| 来源 | 参数与用途 |
| --- | --- |
| 系统随机源 | Python `secrets.token_bytes`。每次重新取样，请保留文件以便复测。 |
| SHA-256 计数器 | 依次计算 UTF-8 种子与从 0 开始的 8 字节大端计数器拼接后的 SHA-256，截取前 N 位。 |
| NIST STS 2.1.2 LCG | 默认种子 23482349。接受 1 到 2147483646 的十进制整数。 |
| NIST STS 2.1.2 SHA-1 | 默认采用 STS 源码中的 XKEY，接受 40 个十六进制字符。 |
| NIST 固定参考样本 | π、e、√2、√3、data.sha1、data.bad_rng。仅截取指定前缀，不循环填充。复核附录示例时取前 1,000,000 位。 |

- **系统随机源**每份文件独立取样，没有可复用种子。需要复测时请保留原文件。
- **有种子的生成器**首份使用输入值，后续各份自动派生种子。历史和报告会记录实际种子，请勿填写敏感信息。
- **固定参考样本**每次只提取一份，不产生新熵。`data.sha1` 与 STS SHA-1 生成器是不同来源。参见[参考数据说明](rnglab/data/nist/README.txt)。
- 系统源与计数器每份最多 1 亿位，STS 生成器每份最多 2,000 万位。整字节保存为高位优先的 `.bin`，其余保存为精确位数的 `.bits` 文本。

程序在检测前检查生成文件的 SHA-256 和有效位数。复用历史任务可保留原生成参数；手动重新导入则按普通输入文件记录。

## 检测标准

**BSI AIS 31 T0 不相交性检验（2011）** 检查重复数据块；**单比特频数**检查 0 和 1 的数量是否均衡。二者不能互相替代。

T0 取每个文件的前 3,145,728 位，分为 65,536 个互不重叠的 48 位块。无重复则通过，发现重复则未通过，长度不足则不可判定。试跑、切分长度和尾段设置均不影响 T0。联合运行时，逐样本检测仍从每份文件开头切分。

此项对应 Killmann 与 Schindler 于 2011 年 9 月 18 日发布的 AIS 20/31 技术附件 v2.0 第 189、208–209 段中的 T0，按单比特输入处理。仅覆盖 Procedure A 的第一步，不含完整复测及认证流程。T0 不会阻断其他检测，其结果在分析和报告中独立列出。以下为原有 33 项逐样本检测。

| 检测集 | 实现与判定口径 |
| --- | --- |
| **NIST SP 800-22 Rev. 1a** | 共 15 项，采用 STS 2.1.2 默认参数。保留 148 个非重叠模板、正反向累加和、Serial 的两个 P 值及随机游走各状态结果。单样本默认 α = 0.01；等长样本至少有 55 个有效 P 值时判断通过率和均匀性，均匀性阈值为 0.0001。 |
| **GM/T 0005—2012** | 共 15 项，按第 4 章及附录参数实现。扑克 m = 4、8，重叠子序列 m = 2、5，二元推导 k = 3、7，自相关 d = 1、2、8、16。α 固定为 0.01；第 5.4 节批量口径使用至少 1,000 个有效百万比特样本。 |
| **BSI AIS 20/31 v2.35 草案** | 选用 §4.6 的原始随机数黑盒 T_RRN、内部随机数黑盒 T_IRN 和 Coron T5。黑盒项使用固定阈值，Coron 在均匀 IID 假设下给出 P 值。设备认证还需区分随机源模型、数据来源、采样环境和复测流程。 |

> BSI 草案 §4.6.3 的 T_IRN(2) 列出了互相不一致的频数常数。本实现按通用扑克公式 (4.185) 对 5,000 个四比特组使用期望频数 312.5，采用该条所列阈值 `[1.03, 57.4]`。

## 多语种报告

界面左上角可切换中文、English、Français。报告语言单独勾选，支持单语、任意双语和三语。只选部分数据集时，程序按所选数据重新计算汇总。预览 HTML 摘要时不显示逐样本明细。

| 格式 | 输出内容 |
| --- | --- |
| HTML | 左侧导览可按语言、章节和数据集跳转。多文件分别成节，未通过的行以浅色标记。 |
| PDF | 纵向 A4，隐藏导览栏。长报告按完整表格行分段渲染，再按顺序合并并校验。 |
| HTML + PDF | 同一次导出生成同名的网页和打印版。 |
| Word | 纵向 A4 摘要，按语种分页。勾选「逐样本结果」时同时输出 CSV 明细。 |
| CSV | 单独导出明细，多语时每种语言一份，如 `report.zh.csv`、`report.en.csv`、`report.fr.csv`。 |

**导出大量数据时**，进度条会显示整理内容、渲染分段、合并校验和保存等阶段。可以切换页面后再回到报告中心查看。只需结论时可取消勾选「逐样本结果」，需要进一步分析时可单独导出 CSV。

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
Start-Process -FilePath .\RandomnessLab.exe -Wait -WindowStyle Hidden -ArgumentList `
  '--batch input.bin --standard all --t0 --languages zh,en,fr --output report.html'
```

上例在便携版目录中运行，对 `input.bin` 执行 33 项逐样本检测并附加 T0，输出三语 HTML。仅需文件预检时使用 `--standard t0`。

| 参数 | 说明 |
| --- | --- |
| `--format auto` | 可选 `auto`、`raw`、`bits`、`hex`。 |
| `--standard nist` | 仅执行 NIST。可选 `gm`、`bsi`、`all`（33 项）或 `t0`（仅文件预检）。 |
| `--t0` | 为所选逐样本检测附加文件级 T0，CSV 每份文件单独增加一条预检结果。 |
| `--languages zh,en,fr` | 指定一个或多个报告语种。 |
| `--language zh` | 未使用 `--languages` 时指定单一语种。 |
| `--bits 1000000` | 设置每段比特数。 |
| `--workers 4` | 设置并行进程数。 |
| `--keep-tail` | 保留不足一段的尾部。 |
| `--output report.html` | 可根据 `.html`、`.pdf`、`.docx` 或 `.csv` 扩展名自动选择格式。 |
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
| `rnglab/report.py` | HTML、PDF、Word 和 CSV 报告渲染与分段合并。 |
| `rnglab/i18n.py` | 三语界面文案。 |
| `tests/` | 输入、算法、缓存和三语报告测试。 |
| `assets/` | 程序图标与界面资源。 |

## 数据、哈希与缓存

- 原始文件使用 SHA-256 识别和追溯。
- 样本 SHA-256 对 MSB 优先打包、末字节补零后的内容计算，并单独记录有效位长。
- 缓存键包含实现版本、样本哈希、位长和检测项。
- 暂停在样本粒度生效；已经提交的结果会保留，重新运行时可复用。
- 运行数据按版本保存在 `%LOCALAPPDATA%\RandomnessLab\v<版本>\results.sqlite3`。数据集列表和备注保存在本机 WebView2 数据中，移出列表不会删除原文件。
- v2.1.1 首次建库时依次查找 v2.1.0、v2.0.2、v2.0.1、v2.0.0，只读复制首个已有数据库中的已结束任务和样本。各版本的后续记录独立保存。生成文件默认在本版数据库旁的 `generated` 子目录。

## 测试与验证

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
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

v2.1.1 实测：22 项单元测试通过。使用两个数据集、2,200 个样本、每个样本 3 项检测，分别导出 PDF 和 HTML + PDF。两次均生成 1,828 页纵向 A4 的三语 PDF，每种语言各有 6,600 条明细，按样本编号核对无缺失或多余记录。

其他验证：

- 与 NIST STS 2.1.2 对首 1,000,000 比特执行全部检测；15 项共 188 个 P 值的最大绝对差为 `4.81601e-7`。
- v2 和 v1.1.2 在 5 组百万比特样本、33 个检测项上的 1,057 条指标及批量汇总一致。对照工具位于 `tools/compare_versions.py`。
- 国密与 BSI 已运行固定序列及全量批次。

## 已知边界

- 当前正式构建目标为 Windows x64。
- BSI 项属于离线实验评估，不等同于设备认证结论。
- 批量通过判定依赖样本数量、样本长度和标准规定的统计前提。
- 统计“通过”仅表示当前检验未拒绝相应假设，不代表随机源在所有场景下安全。
- 报告包含输入路径、哈希及适用的实验种子。对外转发前请检查这些信息。

## 参考资料

- [NIST SP 800-22: Statistical Test Suite](https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software)
- [AIS 20/31 v2.0（2011），第 44 页 T0 和第 54 页 Procedure A](https://cosec.bit.uni-bonn.de/fileadmin/user_upload/teaching/15ss/15ss-taoc/01_AIS31_Functionality_classes_for_random_number_generators.pdf#page=44)
- [NIST STS Windows 操作示例](https://blog.csdn.net/weixin_45224507/article/details/135553468)
- [GM/T 0005—2012 标准扫描件所在仓库](https://github.com/zhebinhu/randomnessTests)
- [BSI AIS 20/31 v2.35 草案](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Certification/Interpretations/AIS_31_Functionality_classes_for_random_number_generators_e.pdf?__blob=publicationFile&v=1)
