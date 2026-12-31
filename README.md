# 介绍

本训练营是储备池计算（Reservoir Computing，简称 RC）的入门教程，帮助初学者快速掌握该领域的核心概念和方法。

## Jupyter 笔记本

本材料使用 Python 作为编程语言。从长远来看，我们的目标是帮助您掌握使用 Jupyter Notebooks 进行交互式实验。以下是按难度顺序列出的代表性设置和执行方法。请选择您首选的设置方法。

### 方法 1：Google Colaboratory (+ Google Drive)(初学者)

Google Colaboratory 是一个基于浏览器的 Jupyter Notebook 前端，适合初学者。除了 Google 帐户之外，无需进行任何其他设置，因为基本软件包(例如 `numpy`、`matplotlib`)已预先安装。此外，您可以将笔记本保存到 Google 云端硬盘，以便稍后查看代码和结果。请注意，免费套餐资源有限，并且会话在不活动一段时间后可能会超时。因此，我们建议您在熟悉基础知识后过渡到本地环境。

0. 创建或登录您的 Google 帐户。
1. 打开[中文课程主页](https://rc-bootcamp.github.io/zh/)，选择要学习的章节，然后点击 Colab 图标打开笔记本。

要保存进度并与 Google 云端硬盘同步，请按照以下步骤操作：

2. 找到配置单元格，勾选 `save_to_drive`（设为 `True`）。如需指定文件夹，请修改 `project_path`。
3. 运行该单元格，按提示授权访问 Google 云端硬盘，以便将笔记本保存到云端硬盘。
4. 设置完成后，进入 [Google Drive](https://drive.google.com) 并找到项目文件夹(例如 `rc-bootcamp...`)。所有必要的文件和笔记本都可以在那里找到。
5. 从云端硬盘打开笔记本。请记住将 `save_to_drive` 设置为 `True` 并根据需要调整 `project_path`，然后在每次启动新会话时进行身份验证，以确保保存更改。

---

### 方法2：uv + VSCode(胜任)

该方法使用包管理工具`uv`创建虚拟环境并在VSCode中运行。推荐给那些想要更认真地进行研发的人。它的多功能性和强大的 VSCode 扩展支持使其即使对于初学者也可以使用(一旦习惯了它就不会那么困难)。

#### 第 1 步：安装 uv

[`uv`](https://github.com/astral-sh/uv)是一个管理Python包的工具。您可以按项目安装软件包，也可以通过记录软件包版本来用于分发(类似于 conda，但 uv 速度极快)。按照[文档](https://docs.astral.sh/uv/getting-started/installation)中的步骤进行安装。以下是最少的步骤。

##### Linux 和 MacOS

打开终端并使用以下命令安装它：

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

然后，通过执行以下命令检查是否已安装：

```sh
uv help
```

##### Windows

打开 PowerShell(打开“开始”菜单，键入“Windows PowerShell”，然后启动 Windows PowerShell 应用程序)并使用以下命令进行安装：

```sh
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

然后，通过执行以下命令检查是否已安装：

```sh
uv help
```

#### 第 2 步：配置 VSCode

[Visual Studio Code（VS Code）](https://code.visualstudio.com/) 是微软开发的跨平台 IDE。
请下载并运行[安装程序](https://code.visualstudio.com/download)。
安装后，可以将目标文件夹拖入 VS Code，也可以在终端运行以下命令打开该文件夹（Windows 请使用 PowerShell）：

```sh
code PATH_TO_DIR
```

VSCode 的主要功能之一是其丰富的扩展生态系统。您可以从左侧的 `Extensions` 选项卡安装扩展。
`.vscode/extensions.json` 中列出了推荐的最低软件包。当您在 VSCode 中打开“扩展”选项卡时，这些包将出现在推荐中，并且只需单击一下即可安装。

#### 第 3 步：创建虚拟环境

当您在 VSCode 中打开文件夹时，文件夹内容将显示在左侧。按 `Ctrl+Shift+@` 打开屏幕底部的终端。输入以下命令来设置虚拟环境：

```sh
uv sync
```

根据`uv.lock`中的信息，将在同一目录中创建`.venv`文件夹并设置虚拟环境。本材料中使用的 Python 内核和软件包将自动安装。这可能需要几分钟。安装完成后，按 `Ctrl+Shift+P` 并选择 `Python: Select Interpreter` 指定内核(本例中为 `.venv`)。对于`.ipynb`文件，从右上角的`Select Kernel`中选择目标Python内核。

如果您使用的是Linux或macOS，可以通过运行以下命令进入虚拟环境：

```sh
source .venv/bin/activate
```

对于 Windows，运行以下命令：

```powershell
.venv\Scripts\activate
```

#### 第 4 步：附加 VSCode 配置(可选)

`Ruff` 是 Python 的 linting 工具，可自动格式化您的代码。通过向 `.vscode/settings.json` 添加以下设置，每当您保存文件时，代码都会自动格式化。

```javascript
{
    "notebook.output.wordWrap": true,
    "[python]": {
        "editor.formatOnSave": true,
        "editor.codeActionsOnSave": {
            "source.fixAll": "explicit",
            "source.organizeImports": "explicit"
        },
        "editor.defaultFormatter": "charliermarsh.ruff"
    },
    "notebook.formatOnSave.enabled": true,
    "notebook.codeActionsOnSave": {
        "notebook.source.fixAll": "explicit",
        "notebook.source.organizeImports": "explicit",
    },
    "jupyter.notebookFileRoot": "${fileDirname}",
}
```
