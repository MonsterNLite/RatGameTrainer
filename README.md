<p align="center">
  <img src="docs/images/cover.png" width="100%" alt="Rat Game Trainer 2.0 · 月夜山林中的小鼠">
</p>

<p align="center">
  <strong>Rat Game 中文修改器</strong> · 按 <kbd>Home</kbd> 呼出磨砂面板，用一只手切换移动、飞行和镜头设置。
</p>

<p align="center">
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/latest/download/RatGameTrainer.exe"><strong>↓ 下载 Windows x64 单文件版</strong></a>
  &nbsp; · &nbsp;
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/latest">发布说明与校验文件</a>
  &nbsp; · &nbsp;
  <a href="#快捷键">快捷键</a>
  &nbsp; · &nbsp;
  <a href="#从源码运行">从源码运行</a>
  &nbsp; · &nbsp;
  <a href="LICENSE">GPL-3.0</a>
</p>

<p align="center">
  <img src="docs/images/panel.png" width="840" alt="角色控制面板，显示老鼠的生命、冲刺、饱食状态及移动、跳跃和交互调节项">
</p>

## 第一次使用

1. 下载 [RatGameTrainer.exe](https://github.com/MonsterNLite/RatGameTrainer/releases/latest/download/RatGameTrainer.exe)，双击运行。单文件版已包含运行环境，无需安装 Python。
2. 启动 Rat Game，等待左下角显示 **已连接**。游戏和修改器的启动顺序不限。建议使用窗口化或无边框全屏。
3. 在 **角色控制** 中选择老鼠或厨师，拖动滑块试调。滚轮可以微调，点击右侧数值即可还原这一项。
4. 按 <kbd>Home</kbd> 收起面板，已开启的功能会继续运行。再次按下或单击托盘图标即可唤回。按 <kbd>Alt</kbd> + <kbd>0</kbd> 重置所有功能。

> [!IMPORTANT]
> 请仅在本地或所有参与者都同意的私人对局使用。无限饱食、笼门秒开和结算操作仅供房主使用。测试模式可能改变死亡和饥饿判定。已经发生的复活、结算等对局变化无法通过重置撤销。

## 界面导览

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

在 [同一版本的发布页](https://github.com/MonsterNLite/RatGameTrainer/releases/latest) 下载 `SHA256SUMS.txt`。在 EXE 所在目录打开 PowerShell，运行以下命令，确认输出与校验文件中的摘要一致。

```powershell
(Get-FileHash .\RatGameTrainer.exe -Algorithm SHA256).Hash
```

</details>

## 从源码运行

开发环境为 Windows x64 和 Python 3.13。运行离线界面预览无需启动游戏，约 12 秒后自动关闭。

```powershell
python -m pip install -r requirements.txt
python src/trainer.py --preview
```

正常启动时去掉 `--preview`。界面、绘图、连接和游戏逻辑分别位于 [trainer.py](src/trainer.py)、[art.py](src/art.py)、[worker.py](src/worker.py) 和 [agent.js](src/agent.js)。

<details>
<summary><strong>离线测试与单文件打包</strong></summary>

先退出其他修改器实例，释放 Home 热键。第二项测试需要 Node.js。

```powershell
python test_ui.py
node test_agent.js
python -m PyInstaller --noconfirm --distpath build/dist --workpath build/work RatGameTrainer.spec
```

生成文件位于 `build/dist/RatGameTrainer.exe`。修改 `agent.js` 后需要重新打包，EXE 才会包含更新后的脚本。

</details>

> [!NOTE]
> v2.0.0 已检查 Windows 界面、热键消息和程序启停。飞行、重置和房间权限使用模拟数据测试，尚未在真实对局验证飞行、复活与结算。游戏更新后兼容性可能变化。

## 开源许可

Rat Game Trainer 采用 [GNU 通用公共许可证第 3 版](LICENSE)（`GPL-3.0-only`）发布。第三方依赖沿用各自的许可证。本项目的授权不涵盖 Rat Game 游戏本体及其资源。
