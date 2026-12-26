# SPDX-License-Identifier: GPL-3.0-only
"""Rat Game Trainer — custom-painted Fluent panel for Windows."""

import os
import sys
import ctypes as ct
from ctypes import wintypes as wt
import time
import json
import logging
import queue
from pathlib import Path
from functools import lru_cache

from PySide6.QtCore import Qt, QTimer, QRectF, QPointF, QLockFile
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
    QPen,
    QLinearGradient,
    QRadialGradient,
    QPixmap,
    QIcon,
    QCursor,
)
from PySide6.QtWidgets import QApplication, QWidget, QSystemTrayIcon
from art import sprite
from worker import FridaWorker, DEFAULT_CONFIG, MARKERS, HOST_ONLY_KEYS, setup_logging, resource_path, VERSION

W, H = 1000, 660
TEXT, SUB, DIM = "#f7f7f7", "#c6c6c6", "#a0a0a0"
ACCENT, INACTIVE = "#eeeeee", "#dadada"
BORDER = "#1affffff"
LEFT, CENTER, RIGHT = [a | Qt.AlignVCenter for a in (Qt.AlignLeft, Qt.AlignHCenter, Qt.AlignRight)]
ORDER = (0, 1, 2, 6, 8, 7, 3, 4, 5)
PAGES = [
    ("person", "角色"),
    ("fly", "飞行"),
    ("camera", "镜头"),
    ("room", "房间"),
    ("layers", "方案"),
    ("settings", "设置"),
    ("eye", "探索"),
    ("tool", "工具"),
    ("radar", "雷达"),
]
ITEMS = ("三角奶酪", "奶酪块", "面包", "饼干", "番茄", "洋葱", "面包屑", "钥匙", "毒药瓶", "电击陷阱")
ITEM_ICONS = ("food", "cube", "bread", "cookie", "tomato", "onion", "crumb", "unlock", "bottle", "bolt")
KEYS = {
    "radar": "M",
    "traps": "N",
    "reticle": "P",
    "rat_god": "1",
    "rat_sprint": "2",
    "rat_hunger": "3",
    "speed": "4",
    "flight": "F",
    "revive": "R",
    "test_mode": "T",
    "cage_instant": "G",
    "reset": "0",
    "steady": "C",
    "free_cam": "V",
    "normal": "5",
    "sudoku": "B",
    "pull_food": "Q",
    "show_players": "X",
    "tool:30": "Z",
    "tool:31": "E",
    "tool:33": "Y",
    "tool:38": "H",
    "tool:40": "J",
    "tool:41": "K",
}
# Order matches GameGoal. Only the current two goals are sent by the helper.
GOAL_INFO = (
    ("洗手间", "堵住男厕马桶", "前往男厕，寻找可以堵住马桶的物品"),
    ("储藏室", "咬断电缆", "找到配电箱，完成电缆谜题"),
    ("吧台", "打开保险箱", ""),
    ("后办公室", "入侵电脑", "找到电脑并完成屏幕上的谜题"),
    ("厨房", "让水槽溢出", "打开厨房的水龙头，让水溢出"),
    ("后办公室", "偷走戒指", "在办公室寻找戒指并带走"),
    ("多处地点", "触发捕鼠夹", "沿标记寻找尚未触发的夹子"),
    ("吧台", "推倒瓶子", "到吧台上寻找可以推动的瓶子"),
    ("洗手间", "让洗手池溢出", "打开洗手间的水龙头，让水溢出"),
    ("洗手间", "堵住女厕马桶", "前往女厕，寻找可以堵住马桶的物品"),
    ("餐厅大厅", "偷走预订牌", "在餐桌上寻找预订标牌"),
    ("吧台", "放空啤酒", "找到啤酒龙头并放空啤酒"),
    ("厨房", "按响铃铛", "前往厨房，找到传菜铃"),
    ("后办公室", "播放磁带", "寻找磁带和播放设备"),
    ("壁炉区", "拨打恶作剧电话", "在壁炉附近寻找电话"),
    ("厨房", "安眠药", "前往厨房，查看安眠药交互点"),
    ("餐厅大厅", "熄灭蜡烛", "沿餐桌寻找还在燃烧的蜡烛"),
    ("入口", "触发警报", "在入口附近找到报警装置"),
    ("厨房", "让燃气泄漏", "前往厨房，寻找燃气开关"),
)

NAMES = {
    "radar": "小地图雷达",
    "traps": "陷阱透视",
    "reticle": "中心准星",
    "alert": "危险预警",
    "alert_range": "预警距离",
    "air_control": "空中操控",
    "sensitivity": "第一人称灵敏度",
    "free_speed": "自由镜头速度",
    "follow_dist": "跟随距离",
    "carry": "搬运时保持加速度",
    "rat_god": "无敌锁血",
    "rat_sprint": "无限冲刺",
    "rat_hunger": "无限饱食",
    "speed": "切换移速",
    "flight": "飞行模式",
    "revive": "一键复活",
    "test_mode": "测试模式",
    "cage_instant": "笼门秒开",
    "free_cam": "切换自由镜头",
    "normal": "恢复常规移动",
    "sudoku": "速解数独",
    "team_share": "房间协作",
    "supply_share": "物品协作",
    "tool:30": "记录位置",
    "tool:31": "前往标记",
    "tool:33": "准星传送",
    "tool:38": "自身解毒",
    "tool:40": "食物下毒",
    "tool:41": "食物消毒",
    "pull_food": "吸取食物",
    "show_players": "角色透视",
    "show_food": "食物透视",
    "show_goals": "任务详情与笼子",
    "explore_range": "探索半径",
    "reset": "重置全部",
    "steady": "稳定镜头",
    "fly_smooth": "平滑升降",
    "fly_boost": "按住加速",
    "sync_speed": "同步两种角色的移速",
    "rat_speed": "移动速度",
    "rat_jump": "跳跃力度",
    "rat_interact": "交互距离",
    "chef_speed": "移动速度",
    "chef_grab": "抓取距离",
    "fly_rate": "升降速度",
    "rat_fov": "老鼠 · 第一人称",
    "chef_fov": "厨师 · 第一人称",
    "third_fov": "老鼠 · 第三人称",
    "free_fov": "自由视角",
    "follow": "跟随当前角色",
    "notify": "游戏内快捷键提示",
    "glass": "磨砂玻璃",
    "key_on": "启用功能快捷键",
    "pin": "窗口置顶",
    "goals": "一键完成任务",
    "rats": "老鼠胜利",
    "chef": "厨师胜利",
}
LIMITS = {
    "alert_range": (2, 25, 1),
    "air_control": (0.25, 3, 0.25),
    "free_speed": (0.25, 5, 0.25),
    "follow_dist": (0.5, 3, 0.25),
    "sensitivity": (0.25, 2, 0.25),
    "explore_range": (5, 100, 5),
    "rat_speed": (1, 5, 0.25),
    "chef_speed": (1, 5, 0.25),
    "rat_interact": (1, 5, 0.25),
    "chef_grab": (1, 5, 0.25),
    "rat_jump": (1, 3, 0.25),
    "fly_rate": (0.25, 3, 0.25),
    "rat_fov": (50, 115, 5),
    "chef_fov": (50, 115, 5),
    "third_fov": (25, 90, 5),
    "free_fov": (25, 100, 5),
}
PREFS = dict(follow=True, notify=True, glass=True, key_on=True, pin=True)
BASE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "RatGameTrainer"
USER = ct.windll.user32
USER.GetForegroundWindow.restype = wt.HWND
USER.GetWindowThreadProcessId.argtypes = [wt.HWND, ct.POINTER(wt.DWORD)]
USER.SetForegroundWindow.argtypes = [wt.HWND]
USER.GetAsyncKeyState.restype = ct.c_short


def foreground_pid():
    pid = wt.DWORD()
    USER.GetWindowThreadProcessId(USER.GetForegroundWindow(), ct.byref(pid))
    return pid.value


def acrylic(hwnd, on):
    # Win11 translucent backdrop on a borderless Qt surface.
    try:
        dwm = ct.windll.dwmapi

        def attr(index, num):
            return dwm.DwmSetWindowAttribute(wt.HWND(hwnd), index, ct.byref(ct.c_int(num)), 4)

        attr(20, 1)
        attr(33, 2)
        attr(34, 0xFFFFFFFE)

        # Qt uses a layered HWND. Extending the DWM frame here makes the blur opaque.
        class Attr(ct.Structure):
            _fields_ = [("key", ct.c_int), ("policy", ct.c_void_p), ("size", ct.c_size_t)]

        policy = (ct.c_int * 4)(4 if on else 0, 0, 0x36181818, 0)
        data = Attr(19, ct.addressof(policy), ct.sizeof(policy))
        return bool(USER.SetWindowCompositionAttribute(wt.HWND(hwnd), ct.byref(data))) and on
    except (OSError, AttributeError):
        return False


def normalized(src):
    dst = DEFAULT_CONFIG.copy()
    if not isinstance(src, dict):
        return dst
    for k, v in src.items():
        if k in LIMITS and type(v) in (int, float):
            lo, hi, step = LIMITS[k]
            v = max(lo, min(hi, v))
            dst[k] = 0 if k.endswith("_fov") and v <= lo else step * round(v / step)
        elif k in dst and type(v) is bool:
            dst[k] = v
    return dst


@lru_cache(maxsize=96)
def font(size, bold=False):
    f = QFont()
    f.setFamilies(["Segoe UI", "Microsoft YaHei UI"])
    f.setPixelSize(size)
    f.setStyleStrategy(QFont.PreferAntialias)
    f.setHintingPreference(QFont.PreferNoHinting)
    f.setWeight(QFont.DemiBold if bold else QFont.Normal)
    return f


class Hint(QWidget):
    def __init__(self):
        super().__init__(
            None,
            Qt.Tool
            | Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.WindowTransparentForInput
            | Qt.WindowDoesNotAcceptFocus,
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.timeout = QTimer(self, singleShot=True)
        self.timeout.timeout.connect(self.hide)

    def popup(self, msg, screen):
        self.msg = msg
        r = screen.availableGeometry()
        self.setGeometry(r.center().x() - 195, r.top() + 42, 390, 46)
        self.show()
        self.update()
        self.timeout.start(1700)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#ef222222"))
        p.setPen(QColor("#55d1d1d1"))
        p.drawRoundedRect(QRectF(1, 1, 388, 44), 14, 14)
        p.setFont(font(14, True))
        p.setPen(QColor(ACCENT))
        p.drawText(self.rect(), CENTER, QFontMetrics(p.font()).elidedText(self.msg, Qt.ElideRight, 358))
        p.end()


class Answer(Hint):
    def present(self, rows):
        if len(rows) != 9 or not all(len(r) == 9 and r.isdigit() for r in rows):
            return
        self.rows = rows
        bounds = (QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()).availableGeometry()
        self.setGeometry(bounds.right() - 309, bounds.top() + 60, 286, 326)
        self.show()
        self.update()
        self.timeout.start(90000)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor("#f0252525"))
        p.setPen(QColor("#66d1d1d1"))
        p.drawRoundedRect(QRectF(1, 1, 284, 324), 14, 14)
        p.setPen(QColor(ACCENT))
        p.setFont(font(15, True))
        p.drawText(QRectF(18, 6, 252, 30), LEFT, "数独答案")
        p.setFont(font(17, True))
        for y, row in enumerate(self.rows):
            for x, val in enumerate(row):
                rect = QRectF(17 + 28 * x, 40 + 28 * y, 27, 27)
                even = (x // 3 + y // 3) % 2 == 0
                p.fillRect(rect, QColor("#20a7a7a7" if even else "#14989898"))
                p.setPen(QColor(ACCENT if even else TEXT))
                p.drawText(rect, CENTER, val)
        p.setPen(QColor(SUB))
        p.setFont(font(12))
        p.drawText(QRectF(10, 292, 266, 30), CENTER, "再次求解可收起  ·  90 秒自动隐藏")
        p.end()


class Panel(QWidget):
    def __init__(self, offline=False):
        super().__init__(None, Qt.FramelessWindowHint | Qt.Window)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setWindowTitle("Rat Game  ·  修改器")
        self.setWindowIcon(QIcon(sprite("logo", ACCENT, 64)))
        self.offline = offline
        self.cfg = DEFAULT_CONFIG.copy()
        self.prefs = PREFS.copy()
        self.keys = KEYS.copy()
        self.slots = {}
        self.store = BASE / "settings.json"
        if not offline:
            self.read_prefs()
        self.page = 0
        self.item_slot = 0
        self.from_x = self.nav_x(0)
        self.page_time = self.hover_time = self.motion_end = 0.0
        self.hover_out = ""
        self.dialog_start = 0.0
        self.dialog_key = ""
        self.motion = QTimer(self)
        self.motion.timeout.connect(self.frame)
        self.role = 0
        self.pane = 0
        self.state = {}
        self.pid = 0
        self.conn = "等待游戏"
        self.last_status = 0
        self.last_role = ""
        self.pending = ""
        self.modal = ""
        self.capture = ""
        self.hover = ""
        self.focus_id = ""
        self.pressed = ""
        self.drag = None
        self.controls = {}
        self.tweens = {}
        self.notice = ""
        self.until = 0
        self.previous = set()
        self.home_registered = False
        self.had_connection = False
        self.sudoku_ack = False
        self.glass = False
        self.hint = Hint()
        self.answer = Answer()
        self.events = queue.Queue()
        self.worker = None
        self.tray = None
        self.setWindowFlag(Qt.WindowStaysOnTopHint, self.prefs["pin"])
        self.fit(QApplication.primaryScreen())
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.poll)
        if not offline:
            js = Path(resource_path("agent.js")).read_text(encoding="utf8")
            self.worker = FridaWorker(self.events, self.cfg.copy, js)
            self.worker.start()
            self.tray = QSystemTrayIcon(self.windowIcon(), self)
            self.tray.setToolTip("小鼠助手")
            self.tray.activated.connect(self.tray_click)
            self.tray.show()
            self.clock.start(20)
        self.apply_frame()

    def fit(self, screen):
        r = screen.availableGeometry()
        self.scale = min(1, (r.width() - 16) / W, (r.height() - 16) / H)
        self.setFixedSize(round(W * self.scale), round(H * self.scale))
        self.move(r.center() - self.rect().center())

    def apply_frame(self):
        hwnd = int(self.winId())
        self.glass = acrylic(hwnd, self.prefs["glass"])
        if not self.offline and not self.home_registered:
            self.home_registered = bool(USER.RegisterHotKey(wt.HWND(hwnd), 73, 0x4000, 0x24))
            logging.info("Home registered=%s, acrylic=%s", self.home_registered, self.glass)

    def release_home(self):
        if self.home_registered:
            USER.UnregisterHotKey(wt.HWND(int(self.winId())), 73)
            self.home_registered = False

    def nativeEvent(self, kind, message):
        if bytes(kind) == b"windows_generic_MSG":
            m = wt.MSG.from_address(int(message))
            if m.message == 0x312 and m.wParam == 73:
                QTimer.singleShot(0, self.toggle_visible)
                return True, 0
        return super().nativeEvent(kind, message)

    def tray_click(self, why):
        if why == QSystemTrayIcon.Trigger:
            self.toggle_visible()

    def toggle_visible(self):
        if self.isVisible() and not self.isMinimized():
            self.capture = self.modal = ""
            self.hide()
            return
        target = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if self.screen() != target or not target.availableGeometry().intersects(self.frameGeometry()):
            self.fit(target)
        self.hint.hide()
        self.from_x = self.nav_x(self.page)
        self.page_time = time.monotonic()
        self.animate()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        USER.SetForegroundWindow(wt.HWND(int(self.winId())))
        self.update()

    def closeEvent(self, e):
        self.clock.stop()
        self.release_home()
        self.hint.close()
        self.answer.close()
        if self.tray:
            self.tray.hide()
        if self.worker:
            self.worker.stop()
            self.worker.join(3)
        e.accept()
        if not self.offline:
            QApplication.quit()

    def read_prefs(self):
        try:
            data = json.loads(self.store.read_text("utf8"))
            self.prefs.update({k: v for k, v in data["prefs"].items() if k in PREFS and type(v) is bool})
            self.slots = {k: normalized(v) for k, v in data["slots"].items() if k in ("1", "2", "3")}
            keys = data["keys"]
            if (
                keys.keys() <= KEYS.keys()
                and len(set(keys.values())) == len(keys)
                and all(len(v) == 1 and v.isascii() and v.isalnum() for v in keys.values())
            ):
                # Preserve existing bindings when introducing new default keys.
                for k, preferred in KEYS.items():
                    if k not in keys:
                        keys[k] = next(
                            v
                            for v in preferred + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
                            if v not in keys.values()
                        )
                self.keys = {k: keys[k] for k in KEYS}
        except FileNotFoundError:
            pass
        except (ValueError, KeyError, AttributeError, TypeError, OSError):
            logging.exception("Invalid settings")

    def save(self):
        if self.offline:
            return
        try:
            BASE.mkdir(parents=True, exist_ok=True)
            tmp = self.store.with_suffix(".tmp")
            tmp.write_text(
                json.dumps(dict(slots=self.slots, prefs=self.prefs, keys=self.keys), indent=2), "utf8"
            )
            tmp.replace(self.store)
        except OSError:
            self.toast("无法保存设置，请检查目录权限")

    def toast(self, msg):
        self.notice = str(msg).splitlines()[0][:140]
        self.until = time.monotonic() + 2.6
        if (
            self.prefs["notify"]
            and (not self.isVisible() or self.isMinimized())
            and self.pid
            and foreground_pid() == self.pid
        ):
            self.hint.popup(self.notice, QApplication.screenAt(QCursor.pos()) or self.screen())
        self.update()

    def hot(self, k):
        return "Alt + " + self.keys[k] if k in self.keys and self.prefs["key_on"] else ""

    def poll(self):
        now = time.monotonic()
        while not self.events.empty():
            self.receive(self.events.get_nowait())
        if self.last_status and now - self.last_status > 3:
            self.state = {}
            self.last_status = 0
            self.clear_explore()
            self.conn = "等待响应"
            self.update()
        if self.notice and now > self.until:
            self.notice = ""
            self.update()
        if self.tweens:
            self.tweens = {k: t for k, t in self.tweens.items() if now - t[0] < 0.19}
            self.update()
        down = lambda v: bool(USER.GetAsyncKeyState(v) & 0x8000)
        keys = set()
        if not self.home_registered and down(0x24):
            keys.add("home")
        if down(0x12) and not down(0x11) and not down(0x10):
            for k, v in self.keys.items():
                if down(ord(v)):
                    keys.add(k)
        fresh = keys - self.previous
        self.previous = keys
        if "home" in fresh:
            self.toggle_visible()
        elif (
            fresh
            and not self.capture
            and not self.modal
            and self.prefs["key_on"]
            and foreground_pid() in (os.getpid(), self.pid or -1)
        ):
            self.act("reset" if "reset" in fresh else sorted(fresh)[0])

    def receive(self, e):
        kind = e[0]
        if kind in ("conn", "conn_poll"):
            if kind == "conn_poll" and self.conn == "等待游戏":
                return
            st = e[1]
            self.conn = {
                "connected": "正在初始化",
                "waiting": "等待游戏",
                "connecting": "正在连接",
                "error": "连接异常",
            }[st]
            self.pid = e[2].get("pid", 0) if st in ("connected", "connecting") else 0
            if st != "connected":
                self.clear_explore()
                if self.had_connection:
                    self.had_connection = False
                    self.sudoku_ack = False
                    self.cfg.update(DEFAULT_CONFIG)
                    self.last_role = ""
                    self.modal = ""
                self.state = {}
                self.last_status = 0
            if st == "error":
                self.toast(e[2].get("msg", "连接失败"))
        elif kind == "agent":
            s = e[1] or {}
            if s.get("type") == "exploreDone":
                self.state.pop("exploreJob", None)
                self.toast(s["msg"])
                return
            if s.get("type") == "log":
                logging.info("Agent %s", s.get("msg"))
                if "异常" in s.get("msg", ""):
                    self.toast(s["msg"])
                return
            if s.get("type") != "status":
                return
            if not s.get("ready"):
                self.clear_explore()
                self.conn = "初始化失败"
                self.state = {}
                self.toast(s.get("error", "请检查游戏版本"))
            else:
                self.conn = "已连接"
                self.had_connection = True
                self.last_status = time.monotonic()
                old_server = self.state.get("isServer")
                self.state = s
                if not self.can_explore() or old_server != s.get("isServer"):
                    self.clear_explore()
                if not s.get("privateRoom"):
                    self.cfg["team_share"] = self.cfg["supply_share"] = False
                if self.guest():
                    for k in HOST_ONLY_KEYS:
                        self.cfg[k] = False
                role = s.get("role")
                if (
                    role != self.last_role
                    and self.prefs["follow"]
                    and role in ("ChefController", "RatController")
                ):
                    self.role = int(role == "ChefController")
                self.last_role = role
        elif kind == "marker_error":
            for k in MARKERS:
                self.cfg[k] = False
            self.toast(e[1])
        elif kind == "agent_js_error":
            logging.error("%s", e[1])
            self.toast(e[1])
        elif kind == "rpc":
            d = e[1]
            self.pending = ""
            if not d.get("ok"):
                logging.warning("Action %s", d)
                self.toast(d.get("err") or "操作失败")
            elif d["action"] != "reset_all":
                result = d.get("res") or {}
                if result.get("job") and self.can_explore():
                    self.state["exploreJob"] = result["job"]
                if result.get("grid") and self.can_explore():
                    self.answer.present(result["grid"])
                self.toast(result.get("msg", "已提交结算"))
        self.update()

    def guest(self):
        return self.state.get("state", -1) >= 1 and not self.state.get("isServer")

    def can_explore(self):
        return self.state.get("state") == 3 and bool(
            self.state.get("privateRoom")
            or (self.state.get("isServer") and self.state.get("players", 1) <= 1)
        )

    def clear_explore(self):
        self.state.pop("points", None)
        self.state.pop("tasks", None)
        self.state.pop("scout", None)
        self.state.pop("exploreJob", None)
        self.answer.hide()
        self.sudoku_ack = False
        for k in MARKERS:
            self.cfg[k] = False
        if self.modal in ("sudoku", "team_share", "supply_share") or self.modal.startswith("batch:"):
            self.modal = ""

    def can_end(self):
        return self.state.get("state") == 3 and self.state.get("isServer")

    def set_value(self, k, v):
        if k in PREFS:
            self.prefs[k] = v
            if k == "pin":
                self.release_home()
                self.setWindowFlag(Qt.WindowStaysOnTopHint, v)
                self.show()
                self.apply_frame()
            elif k == "glass":
                self.glass = acrylic(int(self.winId()), v)
            elif k == "follow" and v:
                self.role = int(self.state.get("role") == "ChefController")
            self.save()
        else:
            self.cfg[k] = v
            if self.cfg["sync_speed"] and k in ("sync_speed", "rat_speed", "chef_speed"):
                src = k if k != "sync_speed" else ("chef_speed" if self.role else "rat_speed")
                self.cfg["rat_speed"] = self.cfg["chef_speed"] = self.cfg[src]
        self.update()

    def request_explore(self, k):
        if self.pending:
            self.toast("请等待上次操作完成")
        elif (
            not self.can_explore()
            or self.state.get("role") != "RatController"
            or self.state.get("ratState", 0) != 0
        ):
            self.toast("请在单人或私人对局中操控清醒的老鼠")
        elif self.state.get("exploreJob") and self.state["exploreJob"] != (1 if k == "sudoku" else 2):
            self.toast("请先停止正在执行的操作")
        elif k == "sudoku" and self.answer.isVisible():
            self.answer.hide()
        elif k == "sudoku" and not self.sudoku_ack and not self.state.get("exploreJob"):
            if not self.isVisible() or self.isMinimized():
                self.toggle_visible()
            self.page = 6
            self.modal = "sudoku"
        elif self.worker:
            self.pending = k
            self.worker.post(k)
            self.toast("正在求解最近的数独…" if k == "sudoku" else "正在寻找无毒食物…")

    def act(self, k):
        self.focus_id = ""
        if k == "camera_page":
            k = "nav:2"
        if k == "edit_keys":
            k = "tab:1"
        if k.startswith("nav:"):
            t = min(1, (time.monotonic() - self.page_time) / 0.19)
            self.from_x = self.nav_x(self.page) + (self.from_x - self.nav_x(self.page)) * (1 - t) ** 3
            self.page_time = time.monotonic()
            self.animate()
            self.page = int(k[-1])
            self.pane = 0
        elif k.startswith("item:"):
            self.item_slot = int(k.split(":")[1])
        elif k.startswith("tool:"):
            self.run_tool(int(k.split(":")[1]))
        elif k.startswith("tab:"):
            self.from_x = self.nav_x(self.page)
            self.page_time = time.monotonic()
            self.animate()
            if self.page == 0:
                self.role = int(k[-1])
            else:
                self.pane = int(k[-1])
        elif k == "close":
            self.close()
        elif k == "min":
            self.showMinimized()
        elif k == "home":
            self.toggle_visible()
        elif k == "reset":
            self.clear_explore()
            self.cfg.update(DEFAULT_CONFIG)
            if self.worker and self.state:
                self.worker.post("reset_all")
            self.toast("全部功能已重置，已保存的方案保留")
        elif k == "normal":
            for key in ("rat_speed", "chef_speed", "rat_jump", "air_control", "carry", "flight"):
                self.cfg[key] = DEFAULT_CONFIG[key]
            self.toast("已还原角色移动并关闭飞行")
        elif k == "free_cam":
            if not self.cfg["test_mode"]:
                self.toast("请先开启测试模式")
            elif not self.worker or not self.state:
                self.toast("请先连接游戏")
            elif not self.pending:
                self.pending = k
                self.worker.post("free_cam")
        elif k == "speed":
            key = (
                "chef_speed"
                if self.state.get("role") == "ChefController" or (not self.last_role and self.role)
                else "rat_speed"
            )
            self.set_value(key, int(self.cfg[key]) % 5 + 1)
            self.toast(("厨师" if key == "chef_speed" else "老鼠") + f"移速  {self.cfg[key]}×")
        elif k in ("sudoku", "pull_food"):
            self.request_explore(k)
        elif k in MARKERS and not self.cfg[k] and not self.can_explore():
            self.toast("请先进入单人或私人对局")
        elif k in ("team_share", "supply_share") and self.state.get("exploreJob"):
            self.toast("请先停止正在执行的操作")
        elif k in ("team_share", "supply_share") and not self.cfg[k]:
            if not self.state.get("privateRoom"):
                self.toast("协作需要私人房间")
            else:
                self.modal = k
        elif k in HOST_ONLY_KEYS and self.guest():
            self.toast("此功能仅房主可用")
        elif k in PREFS or k in self.cfg:
            v = not (self.prefs if k in PREFS else self.cfg)[k]
            self.tweens[k] = (time.monotonic(), v)
            self.set_value(k, v)
            self.animate()
            self.toast(
                NAMES[k]
                + ("已开启" if v else "已关闭")
                + ("  ·  等待连接游戏" if v and not self.state and k in self.cfg else "")
            )
        elif k == "revive":
            if self.pending:
                self.toast("请等待上次操作完成")
            elif self.state.get("role") not in ("RatController", "GhostController"):
                self.toast("需要操控老鼠或幽灵")
            elif self.worker:
                self.pending = k
                self.worker.post("revive")
                self.toast("已请求复活")
        elif k in ("goals", "rats", "chef"):
            if self.can_end() and not self.pending:
                self.modal = k
            else:
                self.toast("仅房主可在对局中操作")
        elif k == "cancel":
            self.modal = self.capture = ""
        elif k == "confirm":
            action = self.modal
            self.modal = ""
            if action.startswith("save:"):
                self.save_slot(action[-1])
            elif action.startswith("batch:"):
                self.run_tool(int(action.split(":")[1]), True)
            elif (
                action in ("team_share", "supply_share")
                and self.can_explore()
                and self.state.get("privateRoom")
            ):
                self.answer.hide()
                self.sudoku_ack = False
                self.set_value(action, True)
                self.toast(NAMES[action] + "已开启")
            elif action == "sudoku":
                self.sudoku_ack = True
                self.request_explore(action)
            elif action and self.can_end() and self.worker and not self.pending:
                self.pending = action
                if action == "goals":
                    self.worker.post("complete_goals")
                else:
                    self.worker.post("end_game", 8 if action == "rats" else 4)
                self.toast("正在等待游戏结算")
            else:
                self.toast("当前对局已变化，操作取消")
        elif k.startswith("save:"):
            if k[-1] in self.slots:
                self.modal = k
            else:
                self.save_slot(k[-1])
        elif k.startswith("load:"):
            if k[-1] in self.slots:
                data = self.slots[k[-1]].copy()
                data["team_share"] = data["supply_share"] = False
                if not self.can_explore():
                    for key in MARKERS:
                        data[key] = False
                self.cfg.update(data)
                if self.guest():
                    for key in HOST_ONLY_KEYS:
                        self.cfg[key] = False
                self.toast("已载入方案 " + k[-1] + ("，房主功能已跳过" if self.guest() else ""))
        elif k.startswith("bind:"):
            self.capture = k[5:]
        elif k == "defaults":
            self.keys = KEYS.copy()
            self.save()
            self.toast("已还原默认快捷键")
        elif k.startswith("orig:"):
            key = k[5:]
            self.set_value(key, DEFAULT_CONFIG[key])
        self.update()

    def save_slot(self, n):
        self.slots[n] = dict(self.cfg, team_share=False, supply_share=False)
        self.toast("已保存到方案 " + n)
        self.save()

    def hit(self, pos):
        pt = pos / self.scale
        return next((k for k, r in reversed(self.controls.items()) if r.contains(pt)), "")

    def slide(self, k, x):
        lo, hi, step = LIMITS[k]
        rect = self.controls.get("slide:" + k)
        if not rect:
            return
        fraction = max(0, min(1, (x - rect.left() - 10) / (rect.width() - 20)))
        v = lo + step * round(fraction * (hi - lo) / step)
        self.set_value(k, 0 if k.endswith("_fov") and v == lo else v)

    def mousePressEvent(self, e):
        k = self.hit(e.position())
        self.focus_id = ""
        if e.button() == Qt.RightButton and k.startswith("slide:"):
            self.act("orig:" + k[6:])
            return
        if e.button() != Qt.LeftButton:
            return
        self.pressed = k
        if k.startswith("slide:"):
            self.slide(k[6:], e.position().x() / self.scale)
        elif not k and not self.modal and not self.capture and e.position().y() < 72 * self.scale:
            self.drag = e.globalPosition().toPoint() - self.pos()
        self.update()

    def mouseMoveEvent(self, e):
        if self.drag is not None:
            self.move(e.globalPosition().toPoint() - self.drag)
        elif self.pressed.startswith("slide:"):
            self.slide(self.pressed[6:], e.position().x() / self.scale)
        else:
            h = self.hit(e.position())
            if h != self.hover:
                self.hover_time = time.monotonic()
                self.hover_out = self.hover
                self.hover = h
                self.animate()
                self.setCursor(Qt.PointingHandCursor if h else Qt.ArrowCursor)
                self.update()

    def leaveEvent(self, e):
        self.hover = ""
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        k = self.pressed
        self.drag = None
        self.pressed = ""
        if k and self.hit(e.position()) == k and not k.startswith("slide:"):
            self.act(k)
        self.update()

    def nudge(self, k, d):
        lo, hi, step = LIMITS[k]
        v = max(lo, min(hi, (self.cfg[k] or lo) + d * step))
        self.set_value(k, 0 if k.endswith("_fov") and v == lo else v)

    def wheelEvent(self, e):
        k = self.hit(e.position())
        if k.startswith("slide:"):
            self.nudge(k[6:], 1 if e.angleDelta().y() > 0 else -1)

    def focusNextPrevChild(self, nxt):
        order = list(self.controls)
        if not order:
            return False
        i = order.index(self.focus_id) if self.focus_id in order else (-1 if nxt else 0)
        self.focus_id = order[(i + (1 if nxt else -1)) % len(order)]
        self.update()
        return True

    def keyPressEvent(self, e):
        key = e.key()
        if key == Qt.Key_Escape:
            if self.capture or self.modal:
                self.act("cancel")
            else:
                self.toggle_visible()
        elif self.capture:
            if 48 <= key <= 57 or 65 <= key <= 90:
                v = chr(key)
                for k, old in self.keys.items():
                    if old == v:
                        self.keys[k] = self.keys[self.capture]
                self.keys[self.capture] = v
                self.capture = ""
                self.save()
                self.toast("快捷键已保存")
        elif self.focus_id in self.controls:
            if self.focus_id.startswith("slide:"):
                if key in (Qt.Key_Left, Qt.Key_Right):
                    self.nudge(self.focus_id[6:], 1 if key == Qt.Key_Right else -1)
            elif key in (Qt.Key_Space, Qt.Key_Return) and not e.isAutoRepeat():
                self.act(self.focus_id)

    # Painting helpers. Hit areas and visuals use the same logical coordinates.
    def box(self, x, y, w, h, r, c, b=None):
        self.p.setPen(QPen(QColor(b), 1) if b else Qt.NoPen)
        self.p.setBrush(QColor(c))
        self.p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def text(self, x, y, w, h, s, size=14, c=TEXT, b=False, a=LEFT):
        f = font(size, b)
        self.p.setFont(f)
        self.p.setPen(QColor(c))
        self.p.drawText(QRectF(x, y, w, h), a, QFontMetrics(f).elidedText(str(s), Qt.ElideRight, int(w)))

    def icon(self, name, x, y, size=19, c=SUB):
        self.p.drawPixmap(QPointF(x, y), sprite(name, c, size))

    def control(self, k, x, y, w, h):
        self.controls[k] = QRectF(x, y + self.p.transform().dy() / self.scale, w, h)
        return self.hover == k or self.pressed == k

    def button(self, k, x, y, w, h, label, active=False, enabled=True, ic=None):
        hot = enabled and self.control(k, x, y, w, h)
        primary = active and enabled
        bg = (
            ("#cccccc" if self.pressed == k else "#ffffff" if hot else "#ebebeb")
            if primary
            else self.surface(k) if enabled else "#07ffffff"
        )
        if enabled and self.pressed == k:
            x, y, w, h = x + 1, y + 1, w - 2, h - 2
        self.box(x, y, w, h, 7, bg, None if primary else BORDER)
        c = ("#171717" if primary else TEXT) if enabled else "#989898"
        if ic:
            tw = QFontMetrics(font(14, True)).horizontalAdvance(label)
            self.icon(ic, x + (w - tw - 25) / 2, y + h / 2 - 9, 18, c)
        self.text(x + (24 if ic else 0), y, w - (24 if ic else 0), h, label, 14, c, True, CENTER)

    def cap(self, x, y, w, label, accent=False):
        self.box(x, y, w, 24, 5, "#30101010", "#42ffffff" if accent else "#27ffffff")
        self.text(x, y - 1, w, 24, label, 12, TEXT if accent else SUB, True, CENTER)

    def switch(self, k, x, y, on, locked=False):
        d = float(on)
        if k in self.tweens:
            start, dest = self.tweens[k]
            t = min(1, (time.monotonic() - start) / 0.16)
            if t >= 1 or on != dest:
                del self.tweens[k]
            else:
                d = 1 - (1 - t) ** 3 if dest else (1 - t) ** 3
        level = int(48 + 190 * d)
        self.box(
            x, y, 40, 22, 11, QColor(level, level, level), None if on else "#666666" if locked else "#aaaaaa"
        )
        knob = int(233 - 200 * d)
        self.box(x + 4 + 18 * d, y + 4, 14, 14, 7, "#888888" if locked else QColor(knob, knob, knob))

    @staticmethod
    def nav_x(i):
        return 24 + 106 * ORDER.index(i)

    def animate(self):
        self.motion_end = time.monotonic() + 0.22
        if not self.motion.isActive():
            self.motion.start(16)
        self.update()

    def frame(self):
        if time.monotonic() >= self.motion_end:
            self.motion.stop()
        self.update()

    def surface(self, k):
        if k and k == self.pressed:
            return "#30ffffff"
        progress = min(1, (time.monotonic() - self.hover_time) / 0.14)
        level = progress if k and k == self.hover else 1 - progress if k and k == self.hover_out else 0
        return f"#{int(14+18*level):02x}ffffff"

    def backdrop(self):
        p = self.p
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 0, W, H), 16, 16)
        p.setClipPath(path)
        g = QLinearGradient(100, 0, 840, H)
        for stop, gray in ((0, 42), (0.38, 23), (0.72, 18), (1, 32)):
            g.setColorAt(stop, QColor(gray, gray, gray, 213 if self.glass else 252))
        p.fillPath(path, g)
        sheen = QRadialGradient(270, -210, 760)
        sheen.setColorAt(0, QColor("#25ffffff"))
        sheen.setColorAt(1, QColor("#00ffffff"))
        p.fillPath(path, sheen)

    def shell(self):
        self.icon("logo", 21, 12, 38)
        self.text(69, 8, 104, 44, "小鼠助手", 19, TEXT, True)
        self.box(178, 22, 1, 18, 0, "#31ffffff")
        s = self.state
        live = s.get("state", -1) >= 1
        self.box(202, 28, 7, 7, 3.5, TEXT if s else "#00000000", SUB)
        desc = [s.get("stateName") or self.conn]
        if live:
            desc.extend(["房主" if s.get("isServer") else "成员", s.get("roleName")])
        self.text(220, 11, 380, 40, "   /   ".join(filter(None, desc)), 13, SUB)
        for k, x, w in (("reset", 601, 144), ("home", 753, 76)):
            if self.control(k, x, 13, w, 36):
                self.box(x, 13, w, 36, 7, self.surface(k))
        self.icon("reset", 611, 22, 18)
        self.text(637, 13, 42, 36, "重置", 13)
        if self.hot("reset"):
            self.cap(677, 19, 61, self.hot("reset"))
        self.cap(761, 19, 60, "Home")
        self.box(839, 22, 1, 18, 0, BORDER)
        for i, k in enumerate(("pin", "min", "close")):
            x = 851 + 44 * i
            hot = self.control(k, x, 13, 38, 36)
            pinned = k == "pin" and self.prefs["pin"]
            if hot or pinned:
                self.box(x, 13, 38, 36, 6, "#37ffffff" if hot and k == "close" else self.surface(k))
            self.icon(k, x + 10, 22, 18, TEXT if hot or pinned else SUB)

        self.box(0, 61, W, 53, 0, "#24000000")
        self.box(0, 114, W, 1, 0, BORDER)
        t = min(1, (time.monotonic() - self.page_time) / 0.19)
        x = self.nav_x(self.page) + (self.from_x - self.nav_x(self.page)) * (1 - t) ** 3
        self.box(x + 4, 68, 96, 40, 7, "#11ffffff")
        self.box(x + 27, 112, 52, 3, 1.5, TEXT)
        for i in ORDER:
            ico, label = PAGES[i]
            x = self.nav_x(i)
            k = f"nav:{i}"
            hot = self.control(k, x, 62, 104, 51)
            if hot and i != self.page:
                self.box(x + 4, 68, 96, 40, 7, self.surface(k))
            c = TEXT if i == self.page or hot else SUB
            self.icon(ico, x + 23, 78, 20, c)
            self.text(x + 51, 62, 48, 51, label, 15, c, i == self.page)
            if i in (1, 8) and self.cfg["flight" if i == 1 else "radar"]:
                self.box(x + 88, 76, 5, 5, 2.5, TEXT)
        self.box(24, 606, 952, 1, 0, BORDER)
        for i, (key, label, ic) in enumerate(
            (("hp", "生命", "heart"), ("sprint", "体力", "bolt"), ("hunger", "饱食", "food"))
        ):
            x = 26 + i * 164
            self.icon(ic, x, 623, 18)
            self.text(x + 25, 615, 32, 34, label, 12, SUB)
            value = s.get(key)
            self.box(x + 59, 631, 48, 3, 1.5, "#3fffffff")
            if value:
                self.box(x + 59, 631, max(3, min(value, 100) * 0.48), 3, 1.5, TEXT)
            self.text(x + 108, 615, 39, 34, "—" if value is None else f"{value}%", 12, TEXT, True, RIGHT)
        status = self.notice
        if not status:
            if self.page in (6, 7, 8) and not self.can_explore():
                status = "进入单人或私人对局后可用"
            elif self.hover.startswith("slide:"):
                status = "滚轮微调    /    右键还原"
            elif self.hover.startswith("orig:"):
                status = "点击还原默认值"
            elif self.hover == "home":
                status = "按 Home 隐藏或唤出面板"
            elif self.hover == "close":
                status = "退出并还原设置"
            elif self.hover == "reset":
                status = "重置全部功能，保留已存方案"
            elif self.hover == "pin":
                status = "取消置顶" if self.prefs["pin"] else "窗口置顶"
            else:
                active = sum(1 for key, v in self.cfg.items() if v != DEFAULT_CONFIG[key])
                status = f"已调整  {active}  项" if active else "默认设置"
        self.text(509, 614, 464, 36, status, 13, TEXT if self.notice else SUB, False, RIGHT)

    def card(self, x, ic, title, note="", y=136, h=450, w=468):
        self.box(x, y + 3, w, h, 13, "#18000000")
        self.box(x, y, w, h, 13, "#12ffffff", "#25ffffff")
        self.icon(ic, x + 21, y + 20, 21, TEXT)
        self.text(x + 53, y + 1, w - 122, 59, title, 17, TEXT, True)
        if note:
            self.text(x + w - 214, y, 192, 60, note, 13, SUB, False, RIGHT)
        self.box(x + 20, y + 60, w - 40, 1, 0, BORDER)

    def tabs(self, x, y, titles, selected):
        width = 80 * len(titles)
        self.box(x, y, width, 34, 8, "#44000000", BORDER)
        for i, name in enumerate(titles):
            left = x + 80 * i
            k = f"tab:{i}"
            hot = self.control(k, left, y, 80, 34)
            if selected == i or hot:
                self.box(left + 3, y + 3, 74, 28, 6, "#39ffffff" if selected == i else self.surface(k))
            self.text(left, y, 80, 34, name, 13, TEXT if selected == i or hot else SUB, selected == i, CENTER)

    def toggle(self, x, y, k, ic, h=62, label=None):
        locked = (
            (k in HOST_ONLY_KEYS and self.guest())
            or (k in MARKERS and not self.can_explore())
            or (k in ("supply_share", "team_share") and not self.state.get("privateRoom"))
        )
        on = (self.prefs if k in PREFS else self.cfg)[k]
        hot = self.control(k, x + 10, y, 448, h)
        if hot:
            self.box(x + 10, y + 2, 448, h - 4, 8, self.surface(k) if hot else "#00ffffff")
        mid = y + h / 2
        c = DIM if locked else TEXT
        self.icon(ic, x + 23, mid - 10, 20, c if on else SUB)
        self.text(x + 56, y, 217, h, label or NAMES[k], 15, c)
        if locked:
            self.icon("lock", x + 290, mid - 8, 16, DIM)
            info = (
                "仅房主"
                if k in HOST_ONLY_KEYS
                else "私人房间" if k in ("team_share", "supply_share") else "待入局"
            )
            self.text(x + 313, y, 72, h, info, 12, DIM)
        elif self.hot(k):
            self.cap(x + 326, mid - 12, 62, self.hot(k), on)
        self.switch(k, x + 406, mid - 11, on, locked)

    def slider(self, x, y, k, ic, h=64):
        lo, hi, _ = LIMITS[k]
        v = self.cfg[k]
        frac = ((v or lo) - lo) / (hi - lo)
        mid = y + h / 2
        self.icon(ic, x + 23, mid - 10, 20, SUB)
        self.text(x + 56, y, 129, h, NAMES[k], 15)
        left, width = x + 199, 157
        hot = self.control("slide:" + k, left - 10, mid - 20, width + 20, 40)
        self.box(left, mid - 2, width, 4, 2, "#40ffffff")
        if frac > 0:
            self.box(left, mid - 2, width * frac, 4, 2, TEXT)
        nx = left + width * frac
        self.box(nx - 10, mid - 10, 20, 20, 10, "#414141", "#69999999")
        r = 7 if hot else 5.5
        self.box(nx - r, mid - r, 2 * r, 2 * r, r, TEXT)
        label = f"{v:g}×"
        if k.endswith("_range"):
            label = f"{v:g} 米"
        if k.endswith("_fov"):
            label = f"{v:g}°" if v else "默认"
        hot = self.control("orig:" + k, x + 378, mid - 16, 68, 32)
        self.box(x + 378, mid - 16, 68, 32, 6, "#27ffffff" if hot else "#2e000000", BORDER)
        self.text(x + 378, mid - 16, 68, 32, label, 14, TEXT if v != DEFAULT_CONFIG[k] else SUB, True, CENTER)

    def action(self, x, y, k, enabled=True, primary=False, label=None, ic=None):
        self.button(
            k,
            x + 22,
            y,
            424,
            44,
            (label or NAMES[k]) + ("     " + self.hot(k) if self.hot(k) else ""),
            primary,
            enabled,
            ic,
        )

    def characters(self):
        self.card(24, "heart", "角色状态")
        self.tabs(310, 149, ("老鼠", "厨师"), self.role)
        self.card(508, "speed", "移动与交互")
        if not self.role:
            toggles = (("rat_god", "god"), ("rat_sprint", "bolt"), ("rat_hunger", "food"), ("carry", "cube"))
            sliders = (
                ("rat_speed", "speed"),
                ("rat_jump", "jump"),
                ("air_control", "wind"),
                ("rat_interact", "reach"),
            )
            self.action(
                24,
                519,
                "revive",
                self.state.get("role") in ("RatController", "GhostController") and not self.pending,
                ic="heart",
            )
        else:
            toggles = (("flight", "fly"), ("steady", "camera"), ("sync_speed", "link"), ("follow", "person"))
            sliders = (
                ("chef_speed", "speed"),
                ("chef_grab", "reach"),
                ("chef_fov", "eye"),
                ("sensitivity", "target"),
            )
            self.button("camera_page", 46, 519, 424, 44, "镜头调节", ic="camera")
        for i, (key, ic) in enumerate(toggles):
            self.toggle(24, 204 + 74 * i, key, ic, 74)
        for i, (key, ic) in enumerate(sliders):
            self.slider(508, 204 + 74 * i, key, ic, 74)
        self.button("speed", 530, 519, 206, 44, "切换移速  " + self.hot("speed"), True)
        self.button("normal", 748, 519, 206, 44, "还原移动  " + self.hot("normal"))

    def flight_page(self):
        self.card(
            24,
            "fly",
            "飞行控制",
            "飞行中" if self.state.get("flying") else "等待角色" if self.cfg["flight"] else "已关闭",
        )
        self.toggle(24, 207, "flight", "fly", 69)
        self.slider(24, 276, "fly_rate", "speed", 69)
        self.toggle(24, 345, "fly_smooth", "wind", 69)
        self.toggle(24, 414, "fly_boost", "bolt", 69)
        self.action(24, 519, "normal", ic="reset")
        self.card(508, "key", "飞行按键", "松开升降键悬停")
        for i, (label, keys) in enumerate(
            (
                ("水平移动", ("W", "A", "S", "D")),
                ("上升", ("Space",)),
                ("下降", ("Ctrl",)),
                ("临时加速  1.8×", ("Shift",)),
            )
        ):
            y = 209 + i * 91
            c = DIM if i == 3 and not self.cfg["fly_boost"] else TEXT
            self.text(533, y, 205, 78, label, 15, c)
            w = 39 if i == 0 else 88
            for j, key in enumerate(keys):
                x = 953 - (w + 7) * (len(keys) - j) + 7
                self.box(x, y + 21, w, 36, 7, "#28000000", "#52ffffff")
                self.box(x + 1, y + 20, w - 2, 34, 6, "#14ffffff")
                self.text(x, y + 18, w, 36, key, 15, c, True, CENTER)
            if i < 3:
                self.box(532, y + 84, 422, 1, 0, BORDER)

    def camera(self):
        self.card(24, "eye", "视野角度")
        for i, (k, ic) in enumerate(
            (
                ("rat_fov", "person"),
                ("third_fov", "camera"),
                ("chef_fov", "chef"),
                ("free_fov", "eye"),
                ("follow_dist", "reach"),
            )
        ):
            self.slider(24, 204 + i * 73, k, ic, 73)
        self.card(508, "camera", "镜头控制")
        self.slider(508, 204, "sensitivity", "target", 72)
        self.slider(508, 276, "free_speed", "speed", 72)
        self.toggle(508, 348, "steady", "wind", 72)
        self.toggle(508, 420, "test_mode", "spark", 72)
        self.action(
            508, 519, "free_cam", self.cfg["test_mode"] and self.state and not self.pending, True, ic="camera"
        )

    def room(self):
        s = self.state
        self.card(24, "players", "房间状态", "私人房间" if s.get("privateRoom") else s.get("stateName", ""))
        for i, (k, label) in enumerate((("players", "玩家"), ("rats", "老鼠"), ("chefs", "厨师"))):
            x = 46 + 145 * i
            self.box(x, 219, 134, 105, 9, "#26000000", BORDER)
            self.text(x, 225, 134, 56, s.get(k, "—"), 26, TEXT, True, CENTER)
            self.text(x, 275, 134, 33, label, 14, SUB, False, CENTER)
        self.toggle(24, 345, "test_mode", "spark", 75)
        self.toggle(24, 420, "cage_instant", "clock", 75)
        self.text(
            47,
            512,
            415,
            45,
            "成员测试模式仅使用本地镜头" if self.guest() else "测试模式会影响死亡和饥饿判定",
            13,
            SUB,
        )
        self.card(508, "flag", "对局结算", "仅房主")
        for i, (k, ic) in enumerate((("goals", "check"), ("rats", "person"), ("chef", "chef"))):
            self.action(508, 235 + i * 82, k, self.can_end() and not self.pending, ic=ic)
        self.text(
            530,
            487,
            424,
            47,
            (
                "派对模式完成任务将直接判定老鼠胜利"
                if s.get("mode") == 2
                else "操作将影响整个房间，执行前需要确认"
            ),
            13,
            SUB,
            False,
            CENTER,
        )

    def profiles(self):
        for i in range(3):
            n = str(i + 1)
            x = 24 + 322 * i
            data = self.slots.get(n)
            self.card(x, "layers", "方案 0" + n, w=308)
            if data:
                for j, (k, label) in enumerate(
                    (
                        ("rat_speed", "老鼠移速"),
                        ("chef_speed", "厨师移速"),
                        ("rat_jump", "跳跃力度"),
                        ("fly_rate", "升降速度"),
                        ("explore_range", "探索半径"),
                    )
                ):
                    self.text(x + 23, 216 + 50 * j, 131, 44, label, 14, SUB)
                    self.text(
                        x + 131,
                        216 + 50 * j,
                        152,
                        44,
                        f"{data[k]:g}" + (" 米" if k == "explore_range" else "×"),
                        15,
                        TEXT,
                        True,
                        RIGHT,
                    )
            else:
                self.icon("layers", x + 134, 298, 40, DIM)
                self.text(x, 351, 308, 30, "空方案", 14, SUB, False, CENTER)
            self.button("save:" + n, x + 20, 518, 128, 45, "覆盖保存" if data else "保存当前", ic="save")
            self.button("load:" + n, x + 160, 518, 128, 45, "载入", True, bool(data))

    def task_cards(self):
        tasks = self.state.get("tasks") or {}
        ids = tasks.get("ids") or []
        hints = tasks.get("hints") or []
        for idx in range(2):
            y = 217 + idx * 179
            self.box(530, y, 424, 166, 10, "#2a000000", BORDER)
            self.text(549, y + 11, 111, 30, f"任务  0{idx+1}", 13, SUB, True)
            if not self.cfg["show_goals"] or idx >= len(ids) or ids[idx] not in range(len(GOAL_INFO)):
                self.text(
                    549,
                    y + 59,
                    383,
                    40,
                    (
                        "未开启任务详情"
                        if not self.cfg["show_goals"]
                        else "等待任务同步" if not tasks else "暂无任务"
                    ),
                    16,
                    SUB,
                )
                continue
            goal = ids[idx]
            location, title, hint = GOAL_INFO[goal]
            self.text(661, y + 11, 274, 30, location, 13, SUB, False, RIGHT)
            self.text(549, y + 46, 386, 43, title, 20, TEXT, True)
            live = hints[idx] if idx < len(hints) else ""
            if goal == 2 and tasks.get("code"):
                live = "保险箱密码     " + "  ".join(tasks["code"])
            self.icon(
                "unlock" if goal == 2 else "bolt" if goal == 1 else "key" if live else "flag",
                549,
                y + 113,
                19,
                TEXT if live else DIM,
            )
            self.text(
                579,
                y + 100,
                356,
                44,
                live or hint or "等待同步",
                16 if live else 14,
                TEXT if live else SUB,
                bool(live),
            )

    def explore(self):
        local = self.guest() and not self.cfg["team_share"]
        self.card(24, "eye", "探索", "成员本地" if local else "房间协作" if self.cfg["team_share"] else "")
        for i, (k, ic) in enumerate(
            (
                ("show_players", "players"),
                ("show_food", "food"),
                ("show_goals", "flag"),
                ("team_share", "link"),
            )
        ):
            self.toggle(24, 203 + 59 * i, k, ic, 59)
        self.slider(24, 439, "explore_range", "radar", 63)
        ready = (
            self.can_explore()
            and not self.pending
            and self.state.get("role") == "RatController"
            and self.state.get("ratState", 0) == 0
        )
        job = self.state.get("exploreJob")
        for i, (k, short) in enumerate((("sudoku", "自动填盘"), ("pull_food", "瞄准拾取"))):
            label = short if local else NAMES[k]
            if job == i + 1:
                label = "停止填写" if i == 0 else "停止拾取"
            if i == 0 and self.answer.isVisible():
                label = "收起答案"
            self.button(
                k,
                46 + 218 * i,
                519,
                206,
                44,
                label + "   " + self.hot(k),
                i == 0,
                ready and (not job or job == i + 1),
            )
        self.card(508, "flag", "本局任务")
        self.task_cards()

    def tool_available(self, cmd):
        if not self.can_explore() or self.pending or self.state.get("exploreJob"):
            return False
        role = self.state.get("role")
        if role not in ("RatController", "ChefController") or (
            role == "RatController" and self.state.get("ratState", 0) != 0
        ):
            return False
        if cmd in (38, 44):
            return role == "RatController"
        if cmd in (31, 32):
            return bool(self.state.get("points", 0) & (1 if cmd == 31 else 2))
        if cmd in (42, 43):
            return self.can_end()
        if cmd in (40, 41) or 60 <= cmd <= 69:
            return self.can_end() or self.cfg["supply_share"] or (cmd == 40 and role == "ChefController")
        return True

    def run_tool(self, cmd, confirmed=False):
        if not self.tool_available(cmd):
            message = "请在单人或私人对局中操作可用角色"
            if self.pending or self.state.get("exploreJob"):
                message = "请先完成当前操作"
            elif self.can_explore():
                if cmd == 31:
                    message = "请先记录位置"
                elif cmd == 32:
                    message = "还没有可返回的位置"
                elif cmd in (38, 44):
                    message = "请切换到清醒的老鼠"
                elif self.guest() and (cmd in (40, 41) or 60 <= cmd <= 69):
                    message = "请双方开启物品协作"
            self.toast(message)
            return
        if cmd in (42, 43) and not confirmed:
            self.modal = "batch:" + str(cmd)
        elif self.worker:
            self.pending = "workshop"
            self.worker.post("workshop", cmd)
        self.update()

    def tool(self, x, y, cmd, label, ic, primary=False):
        self.action(x, y, f"tool:{cmd}", self.tool_available(cmd), primary, label, ic)

    def workshop(self):
        self.card(24, "tool", "工具")
        self.tabs(230, 149, ("传送", "物品", "食物"), self.pane)
        if self.pane == 0:
            self.tool(24, 225, 30, "更新标记" if self.state.get("points", 0) & 1 else "记录位置", "pin", True)
            self.tool(24, 294, 31, "前往标记", "flag")
            self.tool(24, 363, 32, "返回上次", "reset")
            self.tool(24, 432, 33, "准星传送", "target")
            self.slider(24, 505, "explore_range", "radar")
            self.card(508, "arrow", "快速前往")
            goals = (self.state.get("tasks") or {}).get("ids") or []
            for i, (cmd, ic, title) in enumerate(
                (
                    (34, "food", "无毒食物"),
                    (35, "lock", "笼子附近"),
                    (39, "room", "出生点"),
                    (36, "flag", "任务一"),
                    (37, "flag", "任务二"),
                )
            ):
                if cmd in (36, 37) and len(goals) > cmd - 36 and goals[cmd - 36] in range(len(GOAL_INFO)):
                    title += "    " + GOAL_INFO[goals[cmd - 36]][1]
                self.tool(508, 226 + 72 * i, cmd, title, ic)
        elif self.pane == 1:
            slot = self.item_slot
            for i, (ic, label) in enumerate(zip(ITEM_ICONS, ITEMS)):
                x, y = 46 + 218 * (i % 2), 215 + 71 * (i // 2)
                k = f"item:{i}"
                hot = self.control(k, x, y, 206, 58)
                selected = i == slot
                self.box(
                    x,
                    y,
                    206,
                    58,
                    8,
                    "#26ffffff" if selected else self.surface(k),
                    "#9affffff" if selected else BORDER,
                )
                self.icon(ic, x + 15, y + 18, 22, TEXT if selected or hot else SUB)
                self.text(x + 51, y, 113, 58, label, 14, TEXT, selected)
                if selected:
                    self.icon("check", x + 170, y + 19, 19, TEXT)
            self.card(508, "cube", "物品操作")
            self.icon(ITEM_ICONS[slot], 546, 239, 40, TEXT)
            self.text(606, 223, 321, 69, ITEMS[slot], 20, TEXT, True)
            self.tool(508, 306, 60 + slot, "生成一个", "cube", True)
            self.tool(508, 366, 70 + slot, "前往最近物品", "arrow")
            self.toggle(508, 425, "supply_share", "link", 74)
            self.text(532, 514, 420, 44, "成员生成物品需要双方开启协作", 13, SUB)
        else:
            self.tool(24, 224, 40, "最近食物下毒", "bottle")
            self.tool(24, 289, 41, "最近食物消毒", "spark")
            self.toggle(24, 348, "supply_share", "link")
            self.slider(24, 413, "explore_range", "radar")
            for i, cmd in enumerate((42, 43)):
                self.button(
                    f"tool:{cmd}",
                    46 + 218 * i,
                    519,
                    206,
                    44,
                    ("范围下毒", "范围消毒")[i],
                    False,
                    self.tool_available(cmd),
                )
            self.card(508, "heart", "自身急救", "仅老鼠")
            self.tool(508, 225, 38, "自身解毒", "spark", True)
            self.tool(508, 290, 44, "恢复状态", "heart")
            self.box(530, 373, 424, 1, 0, BORDER)
            self.text(531, 388, 421, 51, "房间权限", 15, TEXT, True)
            for i, line in enumerate(
                ("厨师可对附近食物下毒", "成员处理单份食物需要双方开启协作", "范围操作仅房主可用")
            ):
                self.text(531, 444 + 35 * i, 422, 31, line, 13, SUB)

    def settings(self):
        self.tabs(24, 133, ("常规", "快捷键"), self.pane)
        if self.pane == 0:
            self.card(24, "monitor", "窗口与提示", y=186, h=400)
            self.card(508, "settings", "操作偏好", y=186, h=400)
            for i, (k, ic) in enumerate(
                (
                    ("glass", "layers"),
                    ("notify", "spark"),
                    ("follow", "person"),
                    ("key_on", "key"),
                    ("sync_speed", "link"),
                )
            ):
                self.toggle(24 if i < 3 else 508, 260 + 95 * (i % 3), k, ic, 95)
            self.button("edit_keys", 530, 498, 424, 54, "编辑快捷键", ic="key")
        else:
            self.button("defaults", 814, 132, 162, 36, "还原默认按键", ic="reset")
            for i, k in enumerate(self.keys):
                x, y = 24 + 241 * (i // 6), 188 + 67 * (i % 6)
                ck = "bind:" + k
                hot = self.control(ck, x, y, 229, 59)
                self.box(x, y, 229, 59, 8, self.surface(ck), BORDER)
                self.text(x + 14, y, 134, 59, NAMES[k], 14)
                self.cap(x + 151, y + 17, 65, "Alt + " + self.keys[k], hot)

    def dot(self, kind, x, y):
        if kind in (3, 6):
            self.box(x - 5, y - 1, 10, 2, 1, TEXT)
            self.box(x - 1, y - 5, 2, 10, 1, TEXT)
        elif kind == 2:
            self.box(x - 5, y - 5, 10, 10, 1, TEXT)
            self.box(x - 2, y - 2, 4, 4, 0, "#1b1b1b")
        elif kind == 4:
            self.box(x - 2, y - 6, 4, 12, 1, TEXT)
        elif kind == 1:
            self.box(x - 3, y - 3, 7, 7, 1, TEXT)
        else:
            self.box(x - 2, y - 2, 4, 4, 2, SUB)

    def scout(self):
        self.card(24, "radar", "雷达与预警")
        for i, (k, ic) in enumerate(
            (("radar", "radar"), ("traps", "trap"), ("alert", "alert"), ("reticle", "target"))
        ):
            self.toggle(24, 201 + 62 * i, k, ic)
        self.slider(24, 449, "alert_range", "alert", 62)
        self.slider(24, 511, "explore_range", "radar", 62)
        data = self.state.get("scout") or {}
        enabled = self.cfg["radar"] and self.can_explore()
        self.card(
            508, "target", "附近目标", f"半径  {self.cfg['explore_range']:g} 米" if enabled else "雷达已关闭"
        )
        cx, cy, r = 742, 362, 133
        self.box(cx - r, cy - r, 2 * r, 2 * r, r, "#50000000", "#5affffff")
        for size in (44, 89):
            self.box(cx - size, cy - size, 2 * size, 2 * size, size, "#00ffffff", "#29ffffff")
        self.box(cx - r, cy, 2 * r, 1, 0, BORDER)
        self.box(cx, cy - r, 1, 2 * r, 0, BORDER)
        self.p.setPen(Qt.NoPen)
        self.p.setBrush(QColor("#10ffffff"))
        self.p.drawPie(QRectF(cx - r, cy - r, 2 * r, 2 * r), 52 * 16, 76 * 16)
        self.text(cx - 40, 198, 80, 31, "前", 12, SUB, True, CENTER)
        if enabled:
            for kind, x, y in data.get("dots", []):
                self.dot(kind, cx + x * 1.26, cy + y * 1.26)
        self.icon("heading", cx - 11, cy - 11, 22, TEXT)
        for i, label in enumerate(("老鼠", "厨师", "危险", "任务", "食物")):
            self.dot(i + 1, 551 + i * 85, 522)
            self.text(566 + i * 85, 506, 58, 32, label, 13, SUB)
        if self.cfg["alert"] and data.get("alert"):
            self.text(530, 541, 424, 30, data["alert"], 14, TEXT, True, CENTER)

    def dialog(self):
        self.controls.clear()
        self.box(0, 0, W, H, 16, "#a30f0f0f")
        self.box(264, 223, 472, 214, 13, "#2e2e2e", "#54858585")
        if self.capture:
            title = "设置快捷键  ·  " + NAMES[self.capture]
            note = "按任意字母或数字，与 Alt 组合使用。按 Esc 取消。"
        elif self.modal.startswith("batch:"):
            title = "批量" + ("下毒" if self.modal == "batch:42" else "消毒") + "？"
            note = f"将处理周围 {self.cfg['explore_range']} 米内的空闲食物，影响整个房间。"
        elif self.modal == "supply_share":
            title = "开启物品协作？"
            note = "双方开启后可请求生成物品、对单份食物下毒或消毒。"
        elif self.modal == "team_share":
            title = "开启本局房间协作？"
            note = (
                "双方均需开启。请先征得房主同意。"
                if self.guest()
                else "成员可请求远距拾取和填写数独，可能触发成就。"
            )
        elif self.modal == "sudoku":
            title = "填写最近的数独？"
            note = "填入的数字会同步到房间，可能触发 Steam 成就。"
        elif self.modal.startswith("save:"):
            title = "覆盖方案 " + self.modal[-1] + "？"
            note = "此方案中的旧设置将被当前配置替换。"
        else:
            title = "确认执行「" + NAMES[self.modal] + "」？"
            note = "操作会影响整个房间，本局结束后无法撤销。"
        self.text(293, 248, 418, 38, title, 20, TEXT, True)
        self.text(293, 298, 420, 35, note, 14, SUB)
        self.button("cancel", 592 if self.capture else 467, 367, 112, 40, "取消")
        if not self.capture:
            self.button("confirm", 592, 367, 112, 40, "确认", True)

    def paintEvent(self, event):
        self.p = QPainter(self)
        p = self.p
        try:
            p.scale(self.scale, self.scale)
            p.setRenderHints(
                QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing
            )
            self.controls = {}
            self.backdrop()
            self.shell()
            p.save()
            phase = min(1, (time.monotonic() - self.page_time) / 0.18)
            p.setOpacity(1 - 0.42 * (1 - phase) ** 3)
            p.translate(0, 8 * (1 - phase) ** 3)
            [
                self.characters,
                self.flight_page,
                self.camera,
                self.room,
                self.profiles,
                self.settings,
                self.explore,
                self.workshop,
                self.scout,
            ][self.page]()
            p.restore()
            key = self.modal or self.capture
            if key != self.dialog_key:
                self.dialog_key = key
                self.dialog_start = time.monotonic()
                self.animate()
            if key:
                p.save()
                t = min(1, (time.monotonic() - self.dialog_start) / 0.15)
                p.setOpacity(1 - (1 - t) ** 3)
                p.translate(0, 10 * (1 - t) ** 3)
                self.dialog()
                p.restore()
            if self.focus_id in self.controls:
                p.setPen(QPen(QColor(ACCENT), 1.5))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(self.controls[self.focus_id].adjusted(1, 1, -1, -1), 8, 8)
            self.box(0.75, 0.75, W - 1.5, H - 1.5, 16, "#00000000", "#4ec9c9c9")
        finally:
            p.end()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Rat Game Trainer")
    app.setQuitOnLastWindowClosed(False)
    offline = "--preview" in sys.argv
    if not offline:
        BASE.mkdir(exist_ok=True, parents=True)
        lock = QLockFile(str(BASE / "trainer.lock"))
        if not lock.tryLock(50):
            USER.FindWindowW.restype = wt.HWND
            hwnd = USER.FindWindowW(None, "Rat Game  ·  修改器")
            if hwnd:
                USER.ShowWindow(wt.HWND(hwnd), 9)
                USER.SetForegroundWindow(wt.HWND(hwnd))
            return
        setup_logging()
        logging.info("Rat Game Trainer v%s", VERSION)
    window = Panel(offline)
    window.show()
    if offline:
        app.setQuitOnLastWindowClosed(True)
        QTimer.singleShot(12000, app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
