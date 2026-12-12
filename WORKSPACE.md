# 工作区与版本隔离

当前开发版本：`v1.1.0`。

## 目录职责

- 根目录：Git 主工作树，对应 `main` 分支，用于当前开发。源码、测试和项目级配置保留在这里。
- `versions/`：独立版本工作树。`versions/v1.0.0` 是发布的只读快照，`versions/v1.0.2` 和 `versions/v1.1.0` 使用各自的发布分支。
- `shared/`：跨版本共享资料。`docs/` 放项目文档，`samples/` 放演示输入。
- `artifacts/`：按版本隔离的构建产物，保存各版本的 EXE、ZIP、PyInstaller 中间文件和 SPEC。
- `tools/`：工作区维护脚本。

`versions/`、`artifacts/` 和 `shared/` 中的资料不进入源码提交。版本源码由 Git 工作树和标签管理。

## 开发新版本

从工作区根目录为新版本建立独立分支和工作树：

```powershell
.\tools\New-Version.ps1 1.1.0
Set-Location .\versions\v1.1.0
```

新版本在 `versions/v1.1.0` 中修改和测试，分支名为 `release/v1.1.0`。发布前同步更新 `rnglab/catalog.py`、`快速开始.txt` 和必要文档中的版本号。

构建会读取 `rnglab/catalog.py` 中的版本号，并写入：

```text
artifacts/v1.1.0/
  build/
  dist/
    RandomnessLab-v1.1.0.zip
```

可通过以下命令查看所有工作树及其当前提交：

```powershell
git worktree list
```

已发布的版本标签和快照不要删除。需要复查旧版本时，直接进入对应 `versions/v<版本>` 目录，或从标签重新建立临时工作树。
