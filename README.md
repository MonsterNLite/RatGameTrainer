<p align="center">
  <img src="docs/images/cover.png" width="100%" alt="小鼠助手 · 雷达与探索">
</p>

<p align="center">
  <strong>Rat Game 中文修改器 · v2.5.0</strong><br>
  <sub>Windows x64　·　黑白磨砂面板　·　适配 68 配列键盘</sub>
</p>

<p align="center">
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/download/v2.5.0/RatGameTrainer.exe"><strong>↓ 下载 v2.5.0 单文件版</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/tag/v2.5.0">更新说明</a>
  &nbsp; · &nbsp;
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/download/v2.5.0/SHA256SUMS.txt">SHA-256 校验文件</a>
  &nbsp; · &nbsp;
  <a href="LICENSE">GPL-3.0-only</a>
</p>

<p align="center">
  <a href="#第一次使用">快速开始</a>　·
  <a href="#雷达与预警">雷达</a>　·
  <a href="#探索助手">探索</a>　·
  <a href="#实用工具">工具与权限</a>　·
  <a href="#界面导览">界面导览</a>　·
  <a href="#快捷键">快捷键</a>　·
  <a href="#从源码运行">源码构建</a>
</p>

<p align="center">
  <a href="docs/images/panel.png"><img src="docs/images/panel.png" width="840" alt="小鼠助手的角色页，左侧调节角色状态，右侧设置移动和交互，底部显示生命、体力与饱食"></a>
  <br>
  <sub>按 Home 呼出或收起面板。界面截图使用模拟对局数据，点击图片可查看原图。</sub>
</p>

## 第一次使用

1. 退出旧版，下载并运行 [RatGameTrainer.exe](https://github.com/MonsterNLite/RatGameTrainer/releases/download/v2.5.0/RatGameTrainer.exe)。单文件版已包含运行环境，无需安装 Python。
2. 启动 Rat Game，查看顶栏的连接状态和当前角色。游戏和修改器的启动顺序不限。建议使用窗口化或无边框全屏。
3. 按 <kbd>Home</kbd> 切换面板。在「角色」页拖动滑块或用滚轮微调，右键单击滑轨或点击数值可还原单项设置。
4. 收起面板后，已开启的功能会继续运行。按 <kbd>Alt</kbd> + <kbd>0</kbd> 重置功能，保存的方案会保留。

> [!IMPORTANT]
> 请仅在单人游戏或所有参与者同意的私人对局中使用。无限饱食、笼门秒开和结算操作仅供房主使用。测试模式可能改变死亡和饥饿判定。重置无法撤销已同步的棋盘、物品或结算结果。

### v2.5.0 更新速览

| 想做什么 | 去哪里 |
| --- | --- |
| 看附近的厨师、老鼠和陷阱 | 「雷达」开启小地图与危险预警，按 <kbd>Alt</kbd> + <kbd>M</kbd> 快速开关雷达 |
| 查看密码、剪线顺序和其他线索 | 「探索」开启任务详情与笼子，右栏显示本局任务 |
| 记录位置、传送、寻找物品或处理食物 | 「工具」选择传送、物品或食物，参见[成员与房主权限表](#实用工具) |
| 调整空中操控和搬运加速度 | 「角色」选择老鼠。第一人称灵敏度、跟随距离和自由镜头速度在「镜头」里 |
| 排查标记只剩点、文字消失 | 查看[标记显示与排查](#标记显示与排查) |

## 雷达与预警

<p align="center">
  <a href="docs/images/radar.png"><img src="docs/images/radar.png" width="840" alt="黑白雷达面板，带有周围目标的分类图例和右前方捕鼠夹预警"></a>
  <br>
  <sub>雷达与距离预警 · 模拟数据</sub>
</p>

进入单人或私人对局，按 <kbd>Alt</kbd> + <kbd>M</kbd> 开启右上角雷达。**正上方是镜头前方**。大实心方块代表其他老鼠，空心方块代表厨师，十字代表陷阱或有毒食物。想查看任务和食物时，在「探索」里打开对应图层，雷达会增加任务短线和食物小点。

| 操作 | 效果 |
| --- | --- |
| <kbd>Alt</kbd> + <kbd>N</kbd> | 标出尚未触发的捕鼠夹和仍有电的电击陷阱 |
| <kbd>Alt</kbd> + <kbd>P</kbd> | 显示中心准星，可单独开启 |
| 雷达 → 危险预警 | 在准星下方显示最近的陷阱或厨师的方位及距离。可调范围 2 至 25 米，默认 8 米 |
| 雷达 → 探索半径 | 与探索页共用。默认 30 米，可调范围 5 至 100 米 |

雷达、预警、准星和透视只在本机显示。成员可以独立使用，房主无需安装。雷达最多显示 64 个目标，优先保留角色和陷阱。

## 探索助手

进入单人或私人对局后，按 <kbd>Home</kbd> 选择 **探索**。大厅里的操作按钮呈灰色。数独和拾取需要操控清醒的老鼠。

<p align="center">
  <a href="docs/images/member.png"><img src="docs/images/member.png" width="840" alt="探索页同时显示吧台保险箱密码和储藏室剪线顺序"></a>
  <br>
  <sub>私人对局成员视图 · 图中的密码和线色顺序仅作演示</sub>
</p>

### 选择操作方式

| 操作 | 成员独立使用 · 默认 | 房主或双方开启协作 |
| --- | --- | --- |
| <kbd>Alt</kbd> + <kbd>B</kbd> 数独 | 对准可填格启动逐格填写，再按一次停止。移开准星启动则预览答案 | 由房主填写离操作者最近的未完成棋盘，保留锁定数字 |
| <kbd>Alt</kbd> + <kbd>Q</kbd> 食物 | 空手用第一人称瞄准范围内的无毒食物 | 按房主设定的半径，选取离操作者最近的可拾取无毒食物 |

**成员独立使用**时保持「房间协作」关闭，房主无需安装。第一次启动数独需要确认。靠近棋盘并让所有可填格都在交互距离内。程序每点一次数字就等待游戏同步，填写时间取决于题面和网络。走远、被抓或同步超时会中止，已经填入的数字会保留。

**远距瞄准拾取**会临时扩大第一人称交互距离，随后恢复原值。如果目标被挡住，请调整位置。被抓住、躲藏或手中有物品时无法拾取。已被持有、正在交互或藏有老鼠的食物会被跳过。

**房间协作**默认关闭。房主和成员约定好后，在私人对局中分别启动同一版本，打开 **探索 → 房间协作** 并确认。房主开启后，房间内使用同版并开启协作的成员都能发送请求。退出对局或重置时会关闭协作，保存方案也不会记录这个开关。

> [!IMPORTANT]
> 自动填写会改变共享棋盘，可能触发 Steam 成就。成员只想查看答案时，请先关闭协作，移开准星后按 <kbd>Alt</kbd> + <kbd>B</kbd>，再次按下即可收起。

### 任务与画面标记

打开 **任务详情与笼子**，右栏就会显示本局任务。遇到「打开保险箱」时，任务卡片和游戏画面顶部的「保险箱」提示会显示四位密码。密码随本局数据更新，超出标记半径也能查看。

| 开关 | 游戏内显示 |
| --- | --- |
| 角色透视 · <kbd>Alt</kbd> + <kbd>X</kbd> | 显示其他老鼠和厨师，厨师使用白底标记 |
| 食物透视 | 显示食物距离，有毒食物使用白底「有毒」标记 |
| 任务详情与笼子 | 显示当前任务名称、地点、提示、笼子和保险箱密码 |

### 本局解谜线索

| 当前任务 | 面板与游戏内提示 |
| --- | --- |
| 吧台保险箱 | 四位密码，保留开头的 0 |
| 储藏室配电箱 | 从下一根线开始，最多显示六根线的颜色顺序 |
| 后办公室电脑 | 当前加法题及答案 |
| 恶作剧电话 | 本局目标号码 |
| 熄灭蜡烛 | 已熄灭数量和目标数量 |

### 标记显示与排查

- **只有点，没有文字**　目标密集时，标签会尝试八个位置。没有空位或到达文字上限时，仍会保留定位点。稍微转动镜头可让重叠的标记分开。
- **看不到任务或食物**　在「探索」里打开对应图层，并检查探索半径。游戏中的文字标记只绘制在视野内。被拿走、正在交互或藏有老鼠的食物会被跳过。
- **切换选项或场景后标记消失**　新版按图层刷新，单个目标失效时继续绘制其他目标。场景切换时会尝试恢复纯本地绘制，不会重复执行拾取或物品请求。离开对局后需要重新启用。

> [!NOTE]
> 已通过 Windows 面板与热键测试、110 项探索和工具模拟检查，以及 100 盘数独求解测试。密集场景模拟中，60 个目标都保留了定位点。权限表按程序逻辑整理，新增功能和双端协作仍需在真实对局中验证。

## 实用工具

| 传送 | 物品 | 食物与急救 |
| :---: | :---: | :---: |
| [![本局位置和快速前往](docs/images/travel.png)](docs/images/travel.png) | [![物品选择与生成](docs/images/items.png)](docs/images/items.png) | [![处理食物与恢复状态](docs/images/food.png)](docs/images/food.png) |

按 <kbd>Home</kbd> 选择 **工具**。「物品协作」默认关闭。成员和房主都在本局开启后，房主才能处理成员的物品请求。

| 功能 | 成员独立使用 | 开启物品协作的成员 | 房主 |
| --- | --- | --- | --- |
| 记录位置、返回、准星传送 | 可用 | 可用 | 可用 |
| 前往任务、笼子、出生点或附近食物 | 可用 | 可用 | 可用 |
| 前往指定类型的现有物品 | 可用 | 可用 | 可用 |
| 生成物品 | — | 请求房主生成 | 直接生成 |
| 单份食物下毒 | 厨师持毒药瓶并瞄准 | 请求房主处理 | 直接处理 |
| 单份食物消毒 | — | 请求房主处理 | 直接处理 |
| 半径内批量下毒或消毒 | — | — | 确认后处理 |
| 自身解毒、恢复生命和体力 | 仅老鼠 | 仅老鼠 | 仅老鼠 |

**传送**只移动自己。先记录一个本局标记点，之后可随时前往。成功传送会保留上一个位置，换角色、重置或离开对局会清除记录。准星传送使用探索半径。游戏不允许角色同步位置、目标没有落脚空间或没有可定位的任务物体时，传送会停止。

**物品**可选三角奶酪、奶酪块、面包、饼干、番茄、洋葱、面包屑、钥匙、毒药瓶和电击陷阱。点击「前往最近物品」会在当前地图寻找空闲物品，跳过有毒食物。点击「生成一个」会在角色前方尝试生成，所选类型需要当前游戏版本提供对应资源。

**物品协作**与「探索」里的「房间协作」相互独立。双方应使用相同版本。食物处理使用房主设置的半径，每名成员每秒最多一次协作操作。两项协作都不随方案保存。

**食物与急救**中的「下毒」和「消毒」会改变房间内的食物状态，跳过被持有、有人躲藏或正在交互的物品。成员独立操作厨师时，需手持仍有使用次数的毒药瓶并保持瞄准，等待游戏完成交互。「自身解毒」只影响自己操控的老鼠，「恢复状态」还会补满生命和体力。

## 界面导览

| 角色控制 | 探索助手 |
| :--- | :--- |
| [![老鼠和厨师的角色控制](docs/images/panel.png)](docs/images/panel.png) | [![进入对局前的探索助手](docs/images/explore.png)](docs/images/explore.png) |
| 分别设置老鼠和厨师的移动参数。空中操控可单独调节，搬运时可保持原有加速度。 | 进入对局后可切换标记和调整探索半径。大厅中的操作按钮呈灰色。 |

| 飞行模式 | 镜头调节 |
| :--- | :--- |
| [![飞行速度、平滑升降和按住加速](docs/images/flight.png)](docs/images/flight.png) | [![老鼠、厨师和自由镜头的独立视野设置](docs/images/camera.png)](docs/images/camera.png) |
| 升降速度可调至 **0.25× 至 3×**，平滑起步和临时加速可以分别关闭。 | 可分别调整四组视野、第一人称灵敏度、跟随距离和自由镜头速度。 |
| **方案管理** | **快捷键设置** |
| [![三组本地方案的保存和载入](docs/images/profiles.png)](docs/images/profiles.png) | [![适合 68 配列键盘的按键布局](docs/images/shortcuts.png)](docs/images/shortcuts.png) |
| 三个槽位可保存开关、倍率和视野。每次启动后手动载入，复活和结算动作不会被保存。 | 在 **设置 → 快捷键** 中点选键位，再按字母或数字。重复键位自动交换，保留 Alt 前缀。 |

### 飞行与悬停

按 <kbd>Alt</kbd> + <kbd>F</kbd> 开启飞行，水平移动沿用游戏原有按键。室内可从 **0.5×** 开始，开阔场地可试用默认的 **1×**。

| <kbd>Space</kbd> | <kbd>Ctrl</kbd> | <kbd>Shift</kbd> | 松开升降键 |
| :---: | :---: | :---: | :---: |
| 上升 | 下降 | 按住临时加速至 1.8× | 悬停 |

切出游戏会停止升降。关闭飞行后重力恢复，建议先降到地面附近。

## 快捷键

<kbd>Home</kbd> 是全局快捷键，在其他应用中也会响应。下表中的 24 组 Alt 组合仅在游戏或修改器位于前台时生效。可在「设置 → 快捷键」中换绑，旧版的自定义键位会保留。

| 默认按键 | 功能 | 默认按键 | 功能 |
| --- | --- | --- | --- |
| <kbd>Alt</kbd> + <kbd>1</kbd> | 无敌锁血 | <kbd>Alt</kbd> + <kbd>F</kbd> | 开关飞行 |
| <kbd>Alt</kbd> + <kbd>2</kbd> | 无限冲刺 | <kbd>Alt</kbd> + <kbd>R</kbd> | 请求复活或解除眩晕 |
| <kbd>Alt</kbd> + <kbd>3</kbd> | 无限饱食 · 仅房主 | <kbd>Alt</kbd> + <kbd>G</kbd> | 笼门秒开 · 仅房主 |
| <kbd>Alt</kbd> + <kbd>4</kbd> | 移速在 1× 至 5× 之间循环 | <kbd>Alt</kbd> + <kbd>T</kbd> | 开关测试模式 |
| <kbd>Alt</kbd> + <kbd>5</kbd> | 恢复移动、空中操控与搬运，关闭飞行 | <kbd>Alt</kbd> + <kbd>V</kbd> | 测试模式下切换自由镜头 |
| <kbd>Alt</kbd> + <kbd>0</kbd> | 重置全部功能，保留方案 | <kbd>Alt</kbd> + <kbd>C</kbd> | 开关稳定镜头 |
| <kbd>Alt</kbd> + <kbd>B</kbd> | 数独填写或答案 | <kbd>Alt</kbd> + <kbd>Q</kbd> | 食物拾取 |
| <kbd>Alt</kbd> + <kbd>X</kbd> | 角色透视 | <kbd>Alt</kbd> + <kbd>P</kbd> | 中心准星 |
| <kbd>Alt</kbd> + <kbd>M</kbd> | 小地图雷达 | <kbd>Alt</kbd> + <kbd>N</kbd> | 陷阱透视 |
| <kbd>Alt</kbd> + <kbd>Z</kbd> | 记录位置 | <kbd>Alt</kbd> + <kbd>E</kbd> | 前往标记 |
| <kbd>Alt</kbd> + <kbd>Y</kbd> | 准星传送 | <kbd>Alt</kbd> + <kbd>H</kbd> | 自身解毒 |
| <kbd>Alt</kbd> + <kbd>J</kbd> | 单份食物下毒 | <kbd>Alt</kbd> + <kbd>K</kbd> | 单份食物消毒 |

<details>
<summary><strong>面板操作与配置文件</strong></summary>

- 拖动标题栏空白处移动窗口。右上角依次是置顶、最小化、退出。<kbd>Esc</kbd> 可以取消弹窗或收起面板。
- <kbd>Tab</kbd> 和 <kbd>Shift</kbd> + <kbd>Tab</kbd> 可在控件间切换，用左右方向键调整选中的滑块。
- 老鼠和厨师标签用于编辑对应配置。若希望面板自动切换到当前角色，可在设置中打开 **跟随当前角色**。
- 偏好和本地方案保存在 `%LOCALAPPDATA%\RatGameTrainer\settings.json`。如需迁移，请在退出程序后复制此文件。
- 磨砂效果依赖系统桌面合成。关闭 **磨砂玻璃** 可切换为深色实底。

</details>

<details>
<summary><strong>校验下载文件</strong></summary>

从同一版本的 [发布页](https://github.com/MonsterNLite/RatGameTrainer/releases/tag/v2.5.0) 下载 `SHA256SUMS.txt`，放在 EXE 旁边。在该目录打开 PowerShell，运行下列命令。输出 `True` 表示两者一致。

```powershell
$expected = ((Get-Content .\SHA256SUMS.txt -First 1) -split '\s+')[0]
(Get-FileHash .\RatGameTrainer.exe -Algorithm SHA256).Hash -eq $expected
```

</details>

## 从源码运行

开发环境为 Windows x64 和 Python 3.13。运行离线界面预览无需启动游戏，约 12 秒后自动关闭。

```powershell
python -m pip install -r requirements.txt
python src/trainer.py --preview
```

探索模块需要本机 Rat Game 的托管程序集和 .NET Framework 4.x C# 编译器。请在项目根目录运行下列命令。将示例路径替换为本机游戏的 `Managed` 目录。仓库位于游戏目录下时可省略 `-Managed` 参数。

```powershell
.\build_explore.ps1 -Managed 'C:\Program Files (x86)\Steam\steamapps\common\rat game\Rat Game_Data\Managed'
python src/trainer.py
```

[Explore.cs](src/Explore.cs)、[Workshop.cs](src/Workshop.cs)、[Scout.cs](src/Scout.cs) 和 [Sudoku.cs](src/Sudoku.cs) 生成的 `src/RatExplore25.dll` 会与界面一同打包。构建引用本地游戏程序集，发布包不含游戏程序集。

界面、绘图、连接和游戏逻辑分别位于 [trainer.py](src/trainer.py)、[art.py](src/art.py)、[worker.py](src/worker.py) 和 [agent.js](src/agent.js)。

<details>
<summary><strong>离线测试与单文件打包</strong></summary>

先退出其他修改器实例，释放 Home 热键。JavaScript 测试需要 Node.js。

```powershell
python test_ui.py
node test_agent.js
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /optimize+ /out:SolverTests.exe src\Sudoku.cs test_sudoku.cs
.\SolverTests.exe
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /optimize+ /out:ExploreTests.exe src\Sudoku.cs src\Explore.cs src\Workshop.cs src\Scout.cs test_explore.cs
.\ExploreTests.exe
.\build_explore.ps1
python -m PyInstaller --noconfirm --distpath build/dist --workpath build/work RatGameTrainer.spec
```

生成文件位于 `build/dist/RatGameTrainer.exe`。修改 `agent.js` 后需要重新打包，EXE 才会包含更新后的脚本。

</details>

## 开源许可

Rat Game Trainer 采用 [GNU 通用公共许可证第 3 版](LICENSE)（`GPL-3.0-only`）发布。第三方依赖沿用各自的许可证。本项目的授权不涵盖 Rat Game 游戏本体及其资源。
