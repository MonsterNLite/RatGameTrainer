<p align="center">
  <img src="docs/images/cover.png" width="100%" alt="Rat Game Trainer 2.3.0 · 月夜山林中的小鼠">
</p>

<p align="center">
  <strong>Rat Game 中文修改器 v2.3.0</strong> · 按 <kbd>Home</kbd> 呼出磨砂面板，查看本局任务、调整角色和控制飞行。
</p>

<p align="center">
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/latest/download/RatGameTrainer.exe"><strong>↓ 下载 Windows x64 单文件版</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/latest">发布说明与校验文件</a>
  &nbsp; · &nbsp;
  <a href="#探索助手">探索助手</a>
  &nbsp; · &nbsp;
  <a href="#快捷键">快捷键</a>
  &nbsp; · &nbsp;
  <a href="#从源码运行">从源码运行</a>
  &nbsp; · &nbsp;
  <a href="LICENSE">GPL-3.0-only</a>
</p>

<p align="center">
  <img src="docs/images/member.png" width="840" alt="探索助手显示吧台保险箱和储藏室电缆两项任务，以及成员独立操作与标记开关">
  <br>
  <sub>私人房间成员视图 · 使用模拟数据，图中的密码仅作演示</sub>
</p>

## v2.3.0 更新

- **探索助手** 支持数独答案预览、自动填写和远距瞄准拾取。私人房间成员可独立使用，也可选择由房主协助。
- **任务卡片** 覆盖 19 种任务，最多同时显示两项任务的地点和提示。轮到吧台保险箱时，可以直接查看本局密码。
- **画面标记** 优先显示角色和任务，再按距离排列食物。标记重叠时会尝试换位置，画面拥挤时会省略部分标记。

[查看发布说明](https://github.com/MonsterNLite/RatGameTrainer/releases/tag/v2.3.0) · [下载校验文件](https://github.com/MonsterNLite/RatGameTrainer/releases/download/v2.3.0/SHA256SUMS.txt) · [反馈问题](https://github.com/MonsterNLite/RatGameTrainer/issues)

## 第一次使用

1. 下载 [RatGameTrainer.exe](https://github.com/MonsterNLite/RatGameTrainer/releases/latest/download/RatGameTrainer.exe)。如果正在使用旧版，请先退出旧版，再双击新文件。单文件版已包含运行环境，无需安装 Python。
2. 启动 Rat Game，等待左下角显示 **已连接**。游戏和修改器的启动顺序不限。建议使用窗口化或无边框全屏。
3. 在 **角色控制** 中选择老鼠或厨师，拖动滑块试调。滚轮可以微调，点击右侧数值即可还原这一项。
4. 按 <kbd>Home</kbd> 收起面板，已开启的功能会继续运行。再次按下或单击托盘图标即可唤回。按 <kbd>Alt</kbd> + <kbd>0</kbd> 重置所有功能。

> [!IMPORTANT]
> 请仅在本地或所有参与者都同意的私人对局使用。无限饱食、笼门秒开和结算操作仅供房主使用。测试模式可能改变死亡和饥饿判定。已经发生的复活、结算等对局变化无法通过重置撤销。

## 探索助手

进入单人或私人对局后，按 <kbd>Home</kbd> 打开 **探索助手**。大厅里的操作按钮会显示「暂不可用」。数独和拾取需要操控清醒的老鼠。

### 选择操作方式

| 操作 | 成员独立使用 · 默认 | 房主或双方开启协作 |
| --- | --- | --- |
| <kbd>Alt</kbd> + <kbd>B</kbd> 数独 | 对准可填格启动逐格填写，再按一次停止。移开准星启动则预览答案 | 由房主填写离操作者最近的未完成棋盘，保留锁定数字 |
| <kbd>Alt</kbd> + <kbd>Q</kbd> 食物 | 空手用第一人称瞄准范围内的无毒食物 | 按房主设定的半径，选取离操作者最近的可拾取无毒食物 |

**成员独立使用**时保持「房间协作」关闭，房主无需安装。第一次启动数独需要确认。靠近棋盘并让所有可填格都在交互距离内。程序每点一次数字就等待游戏同步，填写时间取决于题面和网络。走远、被抓或同步超时会中止，已经填入的数字会保留。

**远距瞄准拾取**会临时扩大第一人称交互距离，随后恢复原值。如果目标被挡住，请调整位置。被抓住、躲藏或手中有物品时无法拾取。已被持有、正在交互或藏有老鼠的食物会被跳过。

**房间协作**默认关闭。房主和成员约定好后，在私人对局中分别启动 v2.3.0，打开 **探索助手 → 房间协作** 并确认。房主开启后，房间内使用同版并开启协作的成员都能发送请求。退出对局或重置时会关闭协作，保存方案也不会记录这个开关。

> [!IMPORTANT]
> 自动填写会改变共享棋盘，可能触发 Steam 成就。成员只想查看答案时，请先关闭协作，移开准星后按 <kbd>Alt</kbd> + <kbd>B</kbd>，再次按下即可收起。

### 任务与画面标记

打开 **任务详情与笼子**，面板顶部就会显示本局任务。遇到「打开保险箱」时，任务卡片和游戏画面顶部的 `BAR SAFE` 提示会显示四位密码。密码随本局数据更新，超出标记半径也能查看。

| 开关 | 游戏内显示 |
| --- | --- |
| 角色透视 · <kbd>Alt</kbd> + <kbd>X</kbd> | 青色 `RAT` 为其他老鼠，红色 `CHEF` 为厨师 |
| 食物透视 | 黄色 `FOOD` 为无毒食物，红色 `TOXIC` 为有毒食物 |
| 任务详情与笼子 | 紫色标记显示具体目标，例如 `SAFE` 和 `CABLES`。蓝色 `CAGE` 表示笼子 |

标记只在本机显示。探索半径默认 **30 米**，可在 **5 至 100 米**间调整。

> [!NOTE]
> v2.3.0 已通过 Windows 界面、热键、单文件启动与退出测试。100 次数独求解和 58 项探索功能检查均在离线环境完成。成员自动填写、远距拾取、保险箱密码和双端协作仍待真实联机验证。游戏更新可能影响兼容性。

## 界面导览

| 角色控制 | 探索助手 |
| :--- | :--- |
| [![老鼠和厨师的角色控制](docs/images/panel.png)](docs/images/panel.png) | [![进入对局前的探索助手](docs/images/explore.png)](docs/images/explore.png) |
| 分别设置老鼠和厨师的移动参数。带房屋图标的功能仅供房主使用。 | 进入对局后可切换标记和调整探索半径。大厅中会显示暂不可用。 |

| 飞行模式 | 镜头调节 |
| :--- | :--- |
| [![飞行速度、平滑升降和按住加速](docs/images/flight.png)](docs/images/flight.png) | [![老鼠、厨师和自由镜头的独立视野设置](docs/images/camera.png)](docs/images/camera.png) |
| 升降速度可调至 **0.25× 至 3×**，平滑起步和临时加速可以分别关闭。 | 分别设置老鼠第一、第三人称、厨师和自由镜头的视野。稳定镜头可减轻跳跃和落地时的晃动。 |
| **方案管理** | **快捷键设置** |
| [![三组本地方案的保存和载入](docs/images/profiles.png)](docs/images/profiles.png) | [![适合 68 配列键盘的按键布局](docs/images/shortcuts.png)](docs/images/shortcuts.png) |
| 三个槽位可保存开关、倍率和视野。每次启动后手动载入，复活和结算动作不会被保存。 | 在 **偏好设置 → 快捷键** 中点选键位，再按字母或数字。重复键位自动交换，保留 Alt 前缀。 |

### 飞行与悬停

按 <kbd>Alt</kbd> + <kbd>F</kbd> 开启飞行，水平移动沿用游戏原有按键。室内可从 **0.5×** 开始，开阔场地可试用默认的 **1×**。

| <kbd>Space</kbd> | <kbd>Ctrl</kbd> | <kbd>Shift</kbd> | 松开升降键 |
| :---: | :---: | :---: | :---: |
| 上升 | 下降 | 按住临时加速至 1.8× | 悬停 |

切出游戏会停止升降。关闭飞行后重力恢复，建议先降到地面附近。

## 快捷键

<kbd>Home</kbd> 是全局快捷键，在其他应用中也会响应。下表中的 Alt 组合只在游戏或修改器位于前台时生效。

| 默认按键 | 功能 | 默认按键 | 功能 |
| --- | --- | --- | --- |
| <kbd>Alt</kbd> + <kbd>1</kbd> | 无敌锁血 | <kbd>Alt</kbd> + <kbd>F</kbd> | 开关飞行 |
| <kbd>Alt</kbd> + <kbd>2</kbd> | 无限冲刺 | <kbd>Alt</kbd> + <kbd>R</kbd> | 请求复活或解除眩晕 |
| <kbd>Alt</kbd> + <kbd>3</kbd> | 无限饱食 · 仅房主 | <kbd>Alt</kbd> + <kbd>G</kbd> | 笼门秒开 · 仅房主 |
| <kbd>Alt</kbd> + <kbd>4</kbd> | 移速在 1× 至 5× 之间循环 | <kbd>Alt</kbd> + <kbd>T</kbd> | 开关测试模式 |
| <kbd>Alt</kbd> + <kbd>5</kbd> | 恢复移速与跳跃，关闭飞行 | <kbd>Alt</kbd> + <kbd>V</kbd> | 测试模式下切换自由镜头 |
| <kbd>Alt</kbd> + <kbd>0</kbd> | 重置全部功能，保留方案 | <kbd>Alt</kbd> + <kbd>C</kbd> | 开关稳定镜头 |
| <kbd>Alt</kbd> + <kbd>B</kbd> | 数独填写或答案 | <kbd>Alt</kbd> + <kbd>Q</kbd> | 食物拾取 |
| <kbd>Alt</kbd> + <kbd>X</kbd> | 角色透视 | <kbd>Home</kbd> | 显示或隐藏面板 |

<details>
<summary><strong>面板操作与配置文件</strong></summary>

- 拖动标题栏空白处移动窗口。右上角依次是置顶、最小化、退出。<kbd>Esc</kbd> 可以取消弹窗或收起面板。
- <kbd>Tab</kbd> 和 <kbd>Shift</kbd> + <kbd>Tab</kbd> 可在控件间切换，用左右方向键调整选中的滑块。
- 老鼠和厨师标签用于编辑对应配置。若希望面板自动切换到当前角色，可在偏好设置中打开 **跟随当前角色**。
- 偏好和本地方案保存在 `%LOCALAPPDATA%\RatGameTrainer\settings.json`。如需迁移，请在退出程序后复制此文件。
- 磨砂效果依赖系统桌面合成。关闭 **磨砂玻璃** 可切换为深色实底。

</details>

<details>
<summary><strong>校验下载文件</strong></summary>

从同一版本的 [发布页](https://github.com/MonsterNLite/RatGameTrainer/releases/latest) 下载 `SHA256SUMS.txt`，放在 EXE 旁边。在该目录打开 PowerShell，运行下列命令。输出 `True` 表示两者一致。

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

探索模块需要本机 Rat Game 的托管程序集和 .NET Framework 4.x C# 编译器。请在项目根目录运行下列命令。仓库位于游戏目录下时可省略 `-Managed` 参数。

```powershell
.\build_explore.ps1 -Managed 'D:\SteamLibrary\steamapps\common\rat game\Rat Game_Data\Managed'
python src/trainer.py
```

[Explore.cs](src/Explore.cs) 和 [Sudoku.cs](src/Sudoku.cs) 生成的 `src/RatExplore23.dll` 会与界面一同打包。构建引用本地游戏程序集，发布包不含游戏程序集。

界面、绘图、连接和游戏逻辑分别位于 [trainer.py](src/trainer.py)、[art.py](src/art.py)、[worker.py](src/worker.py) 和 [agent.js](src/agent.js)。

<details>
<summary><strong>离线测试与单文件打包</strong></summary>

先退出其他修改器实例，释放 Home 热键。第二项测试需要 Node.js。

```powershell
python test_ui.py
node test_agent.js
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /optimize+ /out:SolverTests.exe src\Sudoku.cs test_sudoku.cs
.\SolverTests.exe
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /optimize+ /out:ExploreTests.exe src\Sudoku.cs src\Explore.cs test_explore.cs
.\ExploreTests.exe
.\build_explore.ps1
python -m PyInstaller --noconfirm --distpath build/dist --workpath build/work RatGameTrainer.spec
```

生成文件位于 `build/dist/RatGameTrainer.exe`。修改 `agent.js` 后需要重新打包，EXE 才会包含更新后的脚本。

</details>

## 开源许可

Rat Game Trainer 采用 [GNU 通用公共许可证第 3 版](LICENSE)（`GPL-3.0-only`）发布。第三方依赖沿用各自的许可证。本项目的授权不涵盖 Rat Game 游戏本体及其资源。
