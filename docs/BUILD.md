[← 返回小鼠助手](../README.md)　·　[下载现成的 Windows 版](https://github.com/MonsterNLite/RatGameTrainer/releases/latest)

# 从源码运行小鼠助手

在 Windows x64 上使用 Python 3.13。以下命令均在仓库根目录的 PowerShell 中执行。只想检查面板布局时，完成第一步即可。

## 1. 预览界面

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/trainer.py --preview
```

预览模式不连接游戏，约 12 秒后自动退出。Python 依赖版本固定在 [requirements.txt](../requirements.txt)。

## 2. 编译探索组件

运行完整版需要本机安装 Rat Game 和 .NET Framework 4.x 的 64 位 C# 编译器。将下方路径换成当前安装目录下的 `Rat Game_Data\Managed`。

```powershell
$managed = 'C:\Program Files (x86)\Steam\steamapps\common\rat game\Rat Game_Data\Managed'
.\build_explore.ps1 -Managed $managed
python src/trainer.py
```

若仓库直接位于游戏目录下，可省略 `-Managed` 参数。[构建脚本](../build_explore.ps1)读取本机托管程序集作为编译引用，输出 `src\RatExplore25.dll`。打包时只带上项目自身的探索组件，游戏程序集留在本机。

## 3. 运行离线测试

请先退出其他小鼠助手实例，让界面测试可以注册 Home 热键。脚本测试需要 Node.js。C# 测试使用模拟对象，无需启动 Steam、游戏或联机房间。

```powershell
python test_ui.py
node test_agent.js

$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
& $compiler /nologo /codepage:65001 /optimize+ /out:SolverTests.exe src\Sudoku.cs test_sudoku.cs
if ($LASTEXITCODE -ne 0) { throw '数独测试编译失败' }
.\SolverTests.exe

$sources = 'src\Sudoku.cs', 'src\Explore.cs', 'src\Workshop.cs', 'src\Scout.cs', 'test_explore.cs'
& $compiler /nologo /codepage:65001 /optimize+ /out:ExploreTests.exe @sources
if ($LASTEXITCODE -ne 0) { throw '探索测试编译失败' }
.\ExploreTests.exe
```

| 测试入口 | 检查内容 |
| --- | --- |
| [test_ui.py](../test_ui.py) | 页面切换、窗口热键、旧配置迁移、权限状态、缩放后的点击区域 |
| [test_agent.js](../test_agent.js) | 飞行与焦点、参数还原、标记开关、任务状态与协作请求 |
| [test_sudoku.cs](../test_sudoku.cs) | 普通与困难题面、无效输入 |
| [test_explore.cs](../test_explore.cs) | 密集标记、对象失效、任务线索、物品与位置操作、协作权限 |

界面测试会将预览图写入 `previews/`。模拟测试能验证本地逻辑，真实游戏中的同步时序、地图变化和双端协作需要在约好的私人对局中另行检查。

## 4. 打包单文件版

关闭正在运行的源码版或旧版程序。确认第二步已经生成最新的探索组件后再打包。

```powershell
python -m PyInstaller --noconfirm --distpath build/dist --workpath build/work RatGameTrainer.spec
.\build\dist\RatGameTrainer.exe --preview
Get-FileHash .\build\dist\RatGameTrainer.exe -Algorithm SHA256
```

输出文件是 `build\dist\RatGameTrainer.exe`。[打包配置](../RatGameTrainer.spec)会收录脚本、探索组件、程序图标与许可文件。修改 C# 后要先重新编译组件，修改 Python 或 JavaScript 后要重新打包才能更新单文件版。

## 代码位置

| 模块 | 入口 |
| --- | --- |
| 面板、动效、快捷键、图标 | [trainer.py](../src/trainer.py) · [art.py](../src/art.py) |
| 游戏连接、角色与镜头参数 | [worker.py](../src/worker.py) · [agent.js](../src/agent.js) |
| 画面标记、协作与任务线索 | [Explore.cs](../src/Explore.cs) · [Scout.cs](../src/Scout.cs) |
| 物品、传送、数独求解 | [Workshop.cs](../src/Workshop.cs) · [Sudoku.cs](../src/Sudoku.cs) |
