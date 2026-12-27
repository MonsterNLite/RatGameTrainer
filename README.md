<p align="center">
  <a href="#快速开始"><img src="docs/images/cover.png" width="100%" alt="小鼠助手 · Rat Game Trainer · 按 Home 呼出或收起面板"></a>
</p>

<p align="center">
  <strong>Rat Game 开源中文修改器</strong><br>
  用雷达找目标，按快捷键飞行和传送。
</p>

<p align="center">
  <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/latest/download/RatGameTrainer.exe"><img src="docs/images/download.png" width="276" alt="下载 RatGameTrainer.exe 单文件版，适用于 Windows x64"></a>
  <br>
  <sub><a href="https://github.com/MonsterNLite/RatGameTrainer/releases/tag/v2.5.0">v2.5.0 更新说明</a> · <a href="https://github.com/MonsterNLite/RatGameTrainer/releases/latest/download/SHA256SUMS.txt">SHA-256 校验</a> · <a href="LICENSE">GPL-3.0-only</a></sub>
</p>

<p align="center">
  <a href="#快速开始">上手</a> · <a href="#雷达与任务">探索</a> · <a href="#飞行与传送">移动</a> · <a href="#联机权限">联机</a> · <a href="#快捷键">键位</a> · <a href="#常见问题">答疑</a>
</p>

## 快速开始

1. 下载并运行 [RatGameTrainer.exe](https://github.com/MonsterNLite/RatGameTrainer/releases/latest/download/RatGameTrainer.exe)。无需安装 Python。升级前请先退出旧版。
2. 进入**单人对局或全员同意的私人房间**。按 <kbd>Home</kbd> 打开面板，在顶栏确认身份和角色。
3. 按 <kbd>Alt</kbd> + <kbd>M</kbd> 打开雷达，再按 <kbd>Home</kbd> 收起面板。右上角的雷达会随镜头转动。

> [!TIP]
> 收起面板后功能继续运行。<kbd>Alt</kbd> + <kbd>0</kbd> 可重置功能、保留方案。已同步的对局变化无法撤销。

## 雷达与任务

**右前方 6.2 米有捕鼠夹，厨师在左后方。** 绕开陷阱去吧台时，就能先看一眼保险箱密码。

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/images/guide-mobile.png">
    <img src="docs/images/guide.png" width="100%" alt="模拟对局图解。右前方 6.2 米有捕鼠夹，左后方的空心方块是厨师。吧台保险箱密码为 7163，储藏室剪线顺序为蓝、红、紫。">
  </picture>
  <br>
  <sub>图解使用示例数据，密码和线色以本局为准。查看面板原图　<a href="docs/images/radar.png">雷达</a>　·　<a href="docs/images/member.png">探索</a></sub>
</p>

**先看方向。** 雷达正上方始终是镜头前方。实心方块是其他老鼠，空心方块是厨师，十字代表陷阱或有毒食物。打开「探索」里的任务和食物图层后，还能看到代表任务的短线和代表食物的小点。

**再看距离。** 「雷达 → 危险预警」会在准星下方提示最近的厨师或陷阱。默认预警距离是 **8 米**，可以调到 2～25 米。雷达与探索共用 **30 米**的默认半径，可调范围是 5～100 米。

**最后看任务。** 打开「探索 → 任务详情与笼子」，面板右栏和游戏画面顶部会显示本局线索。即使保险箱在标记范围外，也能查看密码。

<details>
<summary><strong>查看五种动态线索及探索面板</strong></summary>

| 任务 | 能看到什么 |
| --- | --- |
| 打开保险箱 | 四位密码，保留开头的 0 |
| 咬断电缆 | 从下一根开始的剪线顺序，最多显示六根线 |
| 入侵电脑 | 屏幕上的加法题及答案 |
| 恶作剧电话 | 本局需要拨打的号码 |
| 熄灭蜡烛 | 已熄灭数量和目标数量 |

[![探索面板中的两项模拟任务与成员操作](docs/images/member.png)](docs/images/member.png)

</details>

## 飞行与传送

<p align="center">
  <a href="docs/images/flight.png"><img width="49%" src="docs/images/flight.png" alt="飞行页，可调升降速度、平滑升降和临时加速"></a>
  <a href="docs/images/travel.png"><img width="49%" src="docs/images/travel.png" alt="工具页，可记录位置、返回上次位置或前往任务目标"></a>
  <br>
  <sub>飞行控制与传送面板 · 截图使用模拟数据，点击可查看原图</sub>
</p>

**室内飞行**　按 <kbd>Alt</kbd> + <kbd>F</kbd> 开启飞行，水平移动沿用游戏按键。用 <kbd>Space</kbd> 上升、<kbd>Ctrl</kbd> 下降，松开即可悬停。建议在室内先试 **0.5×**，熟悉后再调快。开启「按住加速」后，升降时按住 <kbd>Shift</kbd> 可临时提速至 1.8 倍。切出游戏会停止升降。关闭飞行前先靠近地面，避免恢复重力后跌落。

**记住回程**　在出发点按 <kbd>Alt</kbd> + <kbd>Z</kbd> 记录位置，探索后按 <kbd>Alt</kbd> + <kbd>E</kbd> 回到标记。传送后想回到刚才的位置，点「工具 → 传送 → 返回上次」。换角色、重置或离开对局会清除位置记录。

**前往目标**　按 <kbd>Alt</kbd> + <kbd>Y</kbd> 前往准星落点，最远距离取决于探索半径。也可直接选择笼子、出生点、无毒食物或本局任务。找不到可站立的位置，或游戏不允许当前角色同步位置时，传送会停止。

<details>
<summary><strong>调整角色、镜头和三组本地方案</strong></summary>

| [角色](docs/images/panel.png) | [镜头](docs/images/camera.png) |
| :--- | :--- |
| [![角色状态、移动与交互](docs/images/panel.png)](docs/images/panel.png) | [![四种视野和镜头控制](docs/images/camera.png)](docs/images/camera.png) |
| 老鼠可调跳跃、空中操控、搬运加速度和交互距离。厨师可调移速与抓取距离。 | 分别调整老鼠第一、第三人称、厨师和自由镜头的视野，也可调整灵敏度、跟随距离与自由镜头速度。 |

拖动滑杆改变数值，滚轮微调，右键单击滑轨或点击右侧数值还原单项。切换老鼠和厨师标签只会切换编辑对象。希望面板跟随游戏角色时，打开「设置 → 跟随当前角色」。

[方案页](docs/images/profiles.png)有三个本地槽位，可以分别保存常用开关、倍率和视野。启动后手动载入。复活、结算等一次性操作及两项协作开关不会随方案保存。

</details>

## 联机权限

**只有成员安装时，也能看雷达、查线索、逐格填数独和瞄准拾取。** 房间协作和物品协作默认关闭。

| 操作 | 成员独立使用 | 房主或双方协作 |
| --- | --- | --- |
| 雷达、透视与提示 | 仅本机显示 | 仅本机显示 |
| 数独 | 逐格填写或预览答案 | 房主填写最近的未完成棋盘 |
| 拾取食物 | 空手用第一人称瞄准无毒食物 | 吸取房主设定范围内最近的无毒食物 |
| 传送与寻物 | 只移动自己 | 只移动自己 |
| 生成物品 | 不可用 | 房主生成，成员可请求 |
| 单份食物下毒 | 厨师手持可用毒药瓶并瞄准 | 房主处理，成员可请求 |
| 单份食物消毒 | 不可用 | 房主处理，成员可请求 |

**仅房主可用**　范围下毒或消毒、无限饱食、笼门秒开和对局结算。

<details>
<summary><strong>成员如何只看数独答案，或让程序自动填写？</strong></summary>

保持「探索 → 房间协作」关闭，操控清醒的老鼠靠近棋盘。首次启动数独时需要确认。

- **只看答案**　让准星离开棋盘格，再按 <kbd>Alt</kbd> + <kbd>B</kbd>。再次按下可收起答案。
- **逐格填写**　对准可填格，按同一组合键。保持所有可填格都在交互距离内。程序会等待游戏确认每次输入，耗时取决于题面和网络。再次按键可中止，已同步的数字会保留。
- **远距拾取**　切到第一人称，空手瞄准范围内的无毒食物，按 <kbd>Alt</kbd> + <kbd>Q</kbd>。被抓、躲藏或目标受阻时无法拾取。

自动填写会改变共享棋盘，可能触发 Steam 成就。

</details>

<details>
<summary><strong>如何开启协作、生成物品或处理食物？</strong></summary>

房主和成员使用相同版本，在私人对局中分别打开需要的开关并确认。两项协作相互独立，默认关闭，每位成员每秒最多发起一次有效协作请求。

- **探索 → 房间协作**　允许成员请求房主填写数独或吸取食物。
- **工具 → 物品协作**　允许成员请求生成物品，或对最近的一份符合条件的食物下毒、消毒。食物处理使用房主的探索半径。

<p align="center">
  <a href="docs/images/items.png"><img src="docs/images/items.png" width="49%" alt="选择物品、生成一个或前往最近物品"></a>
  <a href="docs/images/food.png"><img src="docs/images/food.png" width="49%" alt="处理单份与范围内食物、解毒和恢复状态"></a>
</p>

「物品」提供三角奶酪、奶酪块、面包、饼干、番茄、洋葱、面包屑、钥匙、毒药瓶和电击陷阱。「前往最近物品」查找地图上的空闲物品并跳过有毒食物。「生成一个」会尝试在角色前方生成对应物品，具体类型取决于游戏版本。

「食物」会跳过被持有、有人躲藏或正在交互的食物。老鼠使用「自身解毒」可清除中毒，「恢复状态」还会补满生命与体力。

</details>

## 快捷键

<kbd>Home</kbd> 单独按，在其他应用中也能唤出面板。其余白色功能键配合 <kbd>Alt</kbd> 使用，仅在游戏或小鼠助手位于前台时生效。

[![68 配列默认键位。右上角 Home 切换面板，按住 Alt 搭配高亮的数字或字母键操作。完整文字表见下方。](docs/images/keymap.png)](docs/images/keymap.png)

<details>
<summary><strong>展开全部 24 组默认快捷键</strong></summary>

| 按键 | 操作 | 按键 | 操作 |
| --- | --- | --- | --- |
| `Alt + 1` | 无敌锁血 | `Alt + F` | 开关飞行 |
| `Alt + 2` | 无限冲刺 | `Alt + R` | 请求复活或解除眩晕 |
| `Alt + 3` | 无限饱食，仅房主 | `Alt + G` | 笼门秒开，仅房主 |
| `Alt + 4` | 循环切换 1～5 倍移速 | `Alt + T` | 开关测试模式 |
| `Alt + 5` | 还原移动参数并关闭飞行 | `Alt + V` | 测试模式下切换自由镜头 |
| `Alt + 0` | 重置功能，保留方案 | `Alt + C` | 开关稳定镜头 |
| `Alt + B` | 数独填写或预览 | `Alt + Q` | 拾取食物 |
| `Alt + X` | 角色透视 | `Alt + P` | 中心准星 |
| `Alt + M` | 小地图雷达 | `Alt + N` | 陷阱透视 |
| `Alt + Z` | 记录当前位置 | `Alt + E` | 前往标记 |
| `Alt + Y` | 准星传送 | `Alt + H` | 自身解毒 |
| `Alt + J` | 单份食物下毒 | `Alt + K` | 单份食物消毒 |

测试模式可能改变死亡和饥饿判定。成员使用测试模式时仅能操作本地镜头。

</details>

在[设置 → 快捷键](docs/images/shortcuts.png)中点选要修改的按键，再按字母或数字。重复键位会自动交换，保留 `Alt` 前缀。重新打开程序时会沿用上次的自定义键位。

## 常见问题

<details>
<summary><strong>为什么雷达或探索按钮是灰色的？</strong></summary>

[大厅里的面板](docs/images/explore.png)会锁定探索操作。进入单人或私人对局后检查顶栏身份。数独和食物拾取需要操控清醒的老鼠，部分工具还需要空手或等上次操作结束。

</details>

<details>
<summary><strong>为什么部分标记消失，或只剩一个点？</strong></summary>

先确认对应图层已开启，目标在探索半径内。场景文字只显示在视野内，转动镜头或拉开一点距离能让重叠标签分开。食物被拿走、正在交互或藏有老鼠时会被跳过。

同屏目标密集时，标签会尝试八个不同位置。没有空位时保留定位点。雷达最多显示 64 个目标，优先保留角色和陷阱。离开对局后需要重新打开图层。

</details>

<details>
<summary><strong>如何恢复设置或迁移方案？</strong></summary>

按 <kbd>Alt</kbd> + <kbd>5</kbd> 恢复移速、跳跃、空中操控和搬运设置，同时关闭飞行。换电脑时，先退出程序，再复制以下文件到新电脑的同一相对路径。

```text
%LOCALAPPDATA%\RatGameTrainer\settings.json
```

</details>

<details>
<summary><strong>如何校验下载的 EXE？</strong></summary>

从[同一个发布版本](https://github.com/MonsterNLite/RatGameTrainer/releases/latest)下载 `RatGameTrainer.exe` 和 `SHA256SUMS.txt`。在两个文件所在的目录打开 PowerShell，运行以下命令，输出 `True` 表示一致。

```powershell
$expected = ((Get-Content .\SHA256SUMS.txt -First 1) -split '\s+')[0]
(Get-FileHash .\RatGameTrainer.exe -Algorithm SHA256).Hash -eq $expected
```

</details>

## 开发与反馈

[从源码运行、测试和打包](docs/BUILD.md)　·　[提交问题](https://github.com/MonsterNLite/RatGameTrainer/issues/new)　·　[查看历史版本](https://github.com/MonsterNLite/RatGameTrainer/releases)

v2.5.0 已通过 Windows 面板与热键测试、110 项离线模拟检查和 100 盘数独求解测试。新增功能和双端协作仍需在真实对局中验证。反馈问题时，请附上游戏版本、助手版本、房主或成员身份以及复现步骤。

本项目采用 [GPL-3.0-only](LICENSE) 许可。第三方依赖沿用各自的许可，游戏本体及资源不在本项目授权范围内。
