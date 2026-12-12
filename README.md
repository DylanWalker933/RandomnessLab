# 随机数随机性检测平台 · 阶段一

在 Windows x64 上解压便携 ZIP 后，双击 `RandomnessLab.exe`。页面左上角可切换中文、English 和 Français，界面与检测项名称会同步切换。导出报告时可独立勾选一个、两个或全部三个语种，生成单语种或多语种完整报告。文件导入、样本切分和报表导出见 `快速开始.txt`。本地构建按版本生成 `artifacts/v<版本>/dist/RandomnessLab-v<版本>.zip`，不同版本的构建产物互不覆盖。

## GitHub 发布约定

每个通过验证的正式版本都发布到 `DylanWalker933/RandomnessLab` 的 GitHub Releases，方便按版本查看和下载。在对应的源码提交上创建与程序版本一致的标签（如 `v1.0.0`），将 Windows x64 便携 ZIP 附到 Release，并在发布说明写明变更内容、测试结果和已知限制。发布后核对 ZIP 附件，再把 Release 链接发给项目负责人。

## 检测与判定

| 检测集 | 判定口径 |
| --- | --- |
| NIST SP 800-22 Rev. 1a | 共 15 项，采用 STS 2.1.2 默认参数。保留 148 个非重叠模板、正反向累加和、Serial 的两个 P 值和随机游走各状态结果。单样本默认 α = 0.01。等长样本至少有 55 个有效 P 值时判断通过率和均匀性，均匀性阈值为 0.0001。 |
| GM/T 0005—2012 | 共 15 项，按第 4 章及附录参数实现。扑克 m = 4、8，重叠子序列 m = 2、5，二元推导 k = 3、7，自相关 d = 1、2、8、16。α 固定为 0.01。第 5.4 节的批量口径使用至少 1,000 个有效百万比特样本。保留各参数结果及联合通过率。 |
| BSI AIS 20/31 v2.35 草案 | 项目书未列出三类细目，本版选用 §4.6 的原始随机数黑盒 T_RRN、内部随机数黑盒 T_IRN 和 Coron T5。黑盒应用固定阈值，Coron 在均匀 IID 假设下给出 P 值。设备认证还需区分数据来源、环境和复测流程。 |

BSI 草案 §4.6.3 的 T_IRN(2) 列出了互相不一致的频数常数。本版按通用扑克公式 (4.185) 对 5,000 个四比特组使用期望频数 312.5，采用该条所列阈值 [1.03, 57.4]。

文件独立切分。原始文件使用 SHA-256 追溯。样本 SHA-256 对 MSB 优先打包、末字节零补齐的内容计算，并单独记录有效位长。缓存绑定哈希、有效位长、检测项和实现版本。暂停在样本粒度生效，关闭程序后可用原数据重跑并复用已提交的统计结果。

## 源码与验证

- `rnglab/nist.py`、`gm.py` 和 `bsi.py` 注册检测项。新增项提供 ID、中英法名称与返回 `Outcome` 的计算函数。`inputs.py` 验证并打包文件，`engine.py` 按样本并行调度并管理 SQLite，`gui.py` 和 `report.py` 共用检测目录。
- Windows x64 的 Python 3.14 环境中运行 `./build.ps1` 可重建发布包。版本号默认读取 `rnglab/catalog.py` 的 `VERSION`，也可用 `./build.ps1 -Version 1.1.0` 显式指定。构建脚本使用临时目录中的独立 Python 环境，并把源码、SPEC、中间文件和 ZIP 写入对应版本目录。
- `python -m unittest discover -v` 覆盖输入格式、跨字节切分、各算法基本性质、暂停恢复、缓存和三语报告。
- 在 STS 2.1.2 用默认参数对 `data/data.pi` 的首 1,000,000 比特执行全部检测后，运行 `python -m tests.verify_sts <STS目录>`。实测 15 项的 188 个 P 值最大绝对差为 `4.81601e-7`。
- Windows 11 x64 本机从发布 ZIP 解压，以隔离 PATH、6 个进程运行全部 33 项。用 1,000 段各 1,000,000 比特的固定种子伪随机数据，总耗时约 115 秒，含 Word 和 CSV 报告导出。
- 国密与 BSI 已运行固定序列及全量批次。外部参考程序逐项比对目前覆盖 NIST。

PowerShell 批量运行示例

```powershell
Start-Process -FilePath .\RandomnessLab.exe -Wait -ArgumentList '--batch input.bin --standard all --language zh --output report.html'
```

批量入口可使用 `--languages zh,en,fr` 指定一个或多个报告语种。

## 参考资料

- [CSDN 的 NIST STS Windows 操作示例](https://blog.csdn.net/weixin_45224507/article/details/135553468?utm_source=miniapp_weixin)
- [NIST SP 800-22 文档与 STS 下载](https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software)
- [GM/T 0005—2012 标准扫描件所在仓库](https://github.com/zhebinhu/randomnessTests)
- [BSI AIS 20/31 v2.35 草案](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Certification/Interpretations/AIS_31_Functionality_classes_for_random_number_generators_e.pdf?__blob=publicationFile&v=1)
