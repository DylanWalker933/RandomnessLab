# RandomnessLab 版本隔离

v1 系列由原有独立工作树保存。v2 系列使用独立开发工作树，每个里程碑有单独的本地提交和归档。当前开发版本是 v2.1.1。使用 `git worktree list` 查找工作树。

版本信息由 `src-tauri/tauri.conf.json` 统一提供。每个版本独立存放 SQLite 历史、缓存、生成文件与界面数据集列表。v2.1.1 首次建库只读复制 v2.1.0、v2.0.2、v2.0.1 或 v2.0.0 中首个可用版本的已结束任务与样本，后续互不写入。

## 开发与复验

1. 按 README 准备构建环境。若本机存在 `E:\BigCreate\artifacts\v2-tools` 中的项目级 Rust 工具链，构建脚本仅在当前会话加载该工具链。
2. 运行 `python -m unittest discover -v` 和 `npm.cmd run build`。使用 `./tools/desktop.ps1 -Installer` 生成引擎、窗口和安装程序。`-ReuseEngine` 只适用于 Python 代码及依赖未变更的构建。
3. `node tools/smoke.mjs` 和 `node tools/ui.mjs` 检查便携程序。`python tools/compare_versions.py` 比对本机 `E:\BigCreate\versions\v1.1.2` 和 `E:\BigCreate\测试样本集`，也支持指定旧源码与样本目录作为两个参数。测试不写用户数据库。
4. 本机归档脚本 `tools/checkpoint.ps1` 会执行完整构建和测试，提交当前开发工作树修改并写入 `E:\BigCreate\versions\v<版本>`。归档前检查 `git status`，确保只有本次要保留的源码。已有版本不会被覆盖。归档不推送远端。

## 本地存档

每版含 `source.zip`、`版本记录.txt` 和 `artifacts/v<版本>/dist/`。记录包含提交、验证摘要和 SHA-256。dist 中包含主程序、配套 engine 目录以及便携 ZIP。自 beta.1 起同时保留安装程序。旧版单文件构建流程可在 v1.1.2 工作树中复查。
