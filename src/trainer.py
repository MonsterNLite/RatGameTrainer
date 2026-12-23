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
    QPixmap,
    QIcon,
    QCursor,
)
from PySide6.QtWidgets import QApplication, QWidget, QSystemTrayIcon
from art import sprite, glow, panorama
from worker import FridaWorker, DEFAULT_CONFIG, MARKERS, HOST_ONLY_KEYS, setup_logging, resource_path, VERSION

W, H = 962, 702
TEXT, SUB, DIM = "#f4f8ff", "#bbcadd", "#9caec6"
MINT, BLUE, LILAC, GOLD, PINK = "#83efda", "#92c8ff", "#c2afff", "#ffcf8a", "#ff9db7"
BORDER, CARD = "#20d4e9ff", "#133a5576"
LEFT, CENTER, RIGHT = [a | Qt.AlignVCenter for a in (Qt.AlignLeft, Qt.AlignHCenter, Qt.AlignRight)]
PAGES = [
    ("person", "角色控制"),
    ("fly", "飞行模式"),
    ("camera", "镜头调节"),
    ("room", "房间控制"),
    ("layers", "方案管理"),
    ("settings", "偏好设置"),
    ("eye", "探索助手"),
]
KEYS = {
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

        policy = (ct.c_int * 4)(4 if on else 0, 0, 0x22151121, 0)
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
        p.setBrush(QColor("#ef152333"))
        p.setPen(QColor("#5583efda"))
        p.drawRoundedRect(QRectF(1, 1, 388, 44), 14, 14)
        p.setFont(font(14, True))
        p.setPen(QColor(MINT))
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
        p.setBrush(QColor("#f016253b"))
        p.setPen(QColor("#6683efda"))
        p.drawRoundedRect(QRectF(1, 1, 284, 324), 14, 14)
        p.setPen(QColor(MINT))
        p.setFont(font(15, True))
        p.drawText(QRectF(18, 6, 252, 30), LEFT, "数独答案    /    本机预览")
        p.setFont(font(17, True))
        for y, row in enumerate(self.rows):
            for x, val in enumerate(row):
                rect = QRectF(17 + 28 * x, 40 + 28 * y, 27, 27)
                even = (x // 3 + y // 3) % 2 == 0
                p.fillRect(rect, QColor("#2047c9bc" if even else "#147b98c5"))
                p.setPen(QColor(MINT if even else TEXT))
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
        self.setWindowIcon(QIcon(sprite("logo", MINT, 64)))
        self.offline = offline
        self.cfg = DEFAULT_CONFIG.copy()
        self.prefs = PREFS.copy()
        self.keys = KEYS.copy()
        self.slots = {}
        self.store = BASE / "settings.json"
        if not offline:
            self.read_prefs()
        self.page = 0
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
            self.tray.setToolTip("Rat Game  ·  Home 显示 / 隐藏")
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
                    self.cfg["team_share"] = False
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
        return self.state.get("state") == 3 and (self.state.get("privateRoom") or self.state.get("isServer"))

    def clear_explore(self):
        self.state.pop("tasks", None)
        self.state.pop("exploreJob", None)
        self.answer.hide()
        self.sudoku_ack = False
        for k in MARKERS:
            self.cfg[k] = False
        if self.modal in ("sudoku", "team_share"):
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
        if k.startswith("nav:"):
            self.page = int(k[-1])
            self.pane = 0
        elif k.startswith("tab:"):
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
            for key in ("rat_speed", "chef_speed", "rat_jump", "flight"):
                self.cfg[key] = DEFAULT_CONFIG[key]
            self.toast("已关闭飞行并还原移动速度和跳跃力度")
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
        elif k == "team_share" and self.state.get("exploreJob"):
            self.toast("请先停止正在执行的操作")
        elif k == "team_share" and not self.cfg[k]:
            if not self.state.get("privateRoom"):
                self.toast("协作需要私人房间")
            else:
                self.modal = "team_share"
        elif k in HOST_ONLY_KEYS and self.guest():
            self.toast("此功能仅房主可用")
        elif k in PREFS or k in self.cfg:
            v = not (self.prefs if k in PREFS else self.cfg)[k]
            self.tweens[k] = (time.monotonic(), v)
            self.set_value(k, v)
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
            elif action == "team_share" and self.can_explore() and self.state.get("privateRoom"):
                self.answer.hide()
                self.sudoku_ack = False
                self.set_value("team_share", True)
                self.toast("协作已启用，双方均需使用本版并打开协作")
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
                data["team_share"] = False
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
        self.slots[n] = dict(self.cfg, team_share=False)
        self.toast("已保存到方案 " + n)
        self.save()

    def hit(self, pos):
        pt = pos / self.scale
        return next((k for k, r in reversed(self.controls.items()) if r.contains(pt)), "")

    def slide(self, k, x):
        lo, hi, step = LIMITS[k]
        fraction = max(0, min(1, (x - 615) / 202))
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
                self.hover = h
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
        self.controls[k] = QRectF(x, y, w, h)
        return self.hover == k or self.pressed == k

    def button(self, k, x, y, w, h, label, active=False, enabled=True):
        hot = enabled and self.control(k, x, y, w, h)
        bg = ("#b3f9ed" if hot else MINT) if active and enabled else ("#2dffffff" if hot else "#12ffffff")
        self.box(x, y, w, h, 8, bg, None if active and enabled else BORDER)
        self.text(
            x + 4,
            y,
            w - 8,
            h,
            label,
            13,
            ("#102933" if active else TEXT) if enabled else "#7c8ca4",
            True,
            CENTER,
        )

    def cap(self, x, y, w, label, accent=False):
        self.box(x, y, w, 24, 6, "#2a0b1527", BORDER)
        self.text(x, y, w, 24, label, 12, MINT if accent else SUB, True, CENTER)

    def switch(self, k, x, y, on, locked=False):
        d = float(on)
        if k in self.tweens:
            start, dest = self.tweens[k]
            t = min(1, (time.monotonic() - start) / 0.16)
            if t >= 1 or on != dest:
                del self.tweens[k]
            else:
                d = 1 - (1 - t) ** 3 if dest else (1 - t) ** 3
        self.box(x, y, 44, 24, 12, MINT if on else "#40091928", None if on else "#789fb1ca")
        self.box(x + 5 + 20 * d, y + 5, 14, 14, 7, "#123642" if on else (DIM if locked else "#dae5f4"))

    def backdrop(self):
        p = self.p
        path = QPainterPath()
        path.addRoundedRect(QRectF(0.5, 0.5, W - 1, H - 1), 16, 16)
        p.setClipPath(path)
        p.fillPath(path, QColor("#cd101827" if self.glass else "#141e30"))
        glow(p, 139, 32, 465, "#58395d80")
        glow(p, 832, 84, 455, "#4c554a91")
        glow(p, 527, 685, 410, "#30106d77")
        p.fillRect(0, 0, 202, H, QColor("#42101a2b"))
        p.fillRect(201, 0, 1, H, QColor(BORDER))

    def shell(self):
        self.icon("logo", 23, 22, 41)
        self.text(76, 20, 124, 25, "Rat Game", 19, TEXT, True)
        self.text(77, 44, 122, 20, "TRAINER   /   2.3", 11, DIM, True)
        self.text(27, 92, 145, 20, "游戏", 12, DIM, True)
        self.text(27, 378, 145, 20, "管理", 12, DIM, True)
        for i, (ico, name) in enumerate(PAGES):
            y = (121 + i * 48) if i < 4 else (313 if i == 6 else 407 + (i - 4) * 48)
            hot = self.control("nav:" + str(i), 14, y, 174, 42)
            if self.page == i or hot:
                self.box(14, y, 174, 42, 10, "#2185ecdf" if self.page == i else "#11ffffff")
            if self.page == i:
                self.box(14, y + 11, 3, 20, 1.5, MINT)
            color = MINT if self.page == i else (TEXT if hot else SUB)
            self.icon(ico, 31, y + 11, 20, color)
            self.text(65, y, 118, 42, name, 15, color, i == self.page)
            if i == 1 and self.cfg["flight"]:
                self.box(166, y + 18, 6, 6, 3, MINT)
        hot = self.control("reset", 14, 553, 174, 43)
        if hot:
            self.box(14, 553, 174, 43, 9, "#24ff98ae")
        self.icon("reset", 29, 565, 19, PINK if hot else SUB)
        self.text(58, 553, 66, 43, "全部重置", 14, TEXT)
        if self.hot("reset"):
            self.cap(127, 563, 54, self.hot("reset"))
        self.box(22, 609, 158, 1, 0, BORDER)
        c = MINT if self.state else (PINK if "失败" in self.conn or "异常" in self.conn else GOLD)
        self.box(25, 635, 8, 8, 4, c)
        self.text(45, 625, 141, 26, self.conn, 14, TEXT, True)
        self.text(45, 651, 147, 20, "PID  " + str(self.pid) if self.pid else "Rat Game.exe", 12, DIM)
        self.text(230, 14, 290, 46, PAGES[self.page][1], 25, TEXT, True)
        self.control("home", 645, 17, 136, 36)
        self.cap(650, 23, 53, "Home", self.hover == "home")
        self.text(712, 17, 78, 36, "显示 / 隐藏", 12, SUB)
        for i, k in enumerate(["pin", "min", "close"]):
            x = 809 + 43 * i
            hot = self.control(k, x, 15, 38, 38)
            if hot:
                self.box(x, 15, 38, 38, 9, "#c1c8465f" if k == "close" else "#25ffffff")
            self.icon(k, x + 10, 25, 18, MINT if k == "pin" and self.prefs["pin"] else TEXT)
        if self.notice:
            self.text(233, 660, 696, 26, self.notice, 13, MINT, True)
        else:
            self.icon("key", 232, 665, 17, DIM)
            hints = [
                "滚轮微调倍率，单击数值恢复默认",
                "松开升降键悬停，切出游戏时自动停止升降",
                "滑到最左或单击数值可恢复游戏原始视野",
                "结算前需要再次确认",
                "方案保存在本机，启动时不会自动载入",
                "Home 全局生效，功能键仅在游戏或本面板中响应",
                "成员独立使用时保持协作关闭，操作前请与队友约定",
            ]
            self.text(258, 660, 534, 26, hints[self.page], 12, SUB)
            count = sum(
                self.cfg[k] != v
                for k, v in DEFAULT_CONFIG.items()
                if k not in ("fly_rate", "fly_smooth", "fly_boost", "sync_speed", "explore_range")
            )
            self.text(790, 660, 142, 26, f"已启用  {count}  项", 12, MINT if count else DIM, False, RIGHT)

    def hero(self):
        self.p.drawPixmap(230, 76, panorama())
        self.box(230, 76, 704, 126, 15, "#00000000", BORDER)
        s = self.state
        live = s.get("state", -1) >= 1
        label = ("房主" if s.get("isServer") else "客人") if live else "未进入房间"
        title = s.get("stateName", self.conn)
        self.text(252, 87, 145, 36, title, 20, TEXT, True)
        offset = 252 + QFontMetrics(font(20, True)).horizontalAdvance(title) + 16
        self.text(
            offset,
            89,
            330,
            33,
            " /    " + label + ("    ·    " + s.get("roleName", "—") if live else ""),
            13,
            "#cddff1",
        )
        for i, (key, name, ic, c) in enumerate(
            [
                ("hp", "生命", "heart", PINK),
                ("sprint", "冲刺", "bolt", BLUE),
                ("hunger", "饱食", "food", GOLD),
            ]
        ):
            x = 253 + i * 132
            self.icon(ic, x, 140, 16, c)
            self.text(x + 22, 135, 45, 26, name, 13, TEXT)
            value = s.get(key)
            self.text(x + 60, 135, 47, 26, "—" if value is None else f"{value}%", 13, TEXT, True, RIGHT)
            self.box(x, 171, 107, 4, 2, "#34e4f0ff")
            if value:
                self.box(x, 171, max(3, min(value, 100) * 1.07), 4, 2, c)

    def tabs(self, titles, selected, note=""):
        self.box(230, 218, 200, 38, 10, "#40091221", BORDER)
        for i, t in enumerate(titles):
            x = 234 + i * 96
            hot = self.control("tab:" + str(i), x, 221, 96, 32)
            if selected == i or hot:
                self.box(x, 222, 96, 30, 7, "#3284f3df" if selected == i else "#16ffffff")
            self.text(x, 221, 96, 32, t, 14, MINT if selected == i else SUB, True, CENTER)
        self.text(440, 217, 494, 40, note, 13, SUB, False, RIGHT)

    def row(self, y, ico, name, desc, color=MINT, key=None, lock=False):
        hot = key and self.control(key, 230, y, 704, 58)
        self.box(230, y, 704, 58, 11, "#21e7f4ff" if hot else "#0fe9f6ff", BORDER)
        self.box(246, y + 11, 36, 36, 10, "#16" + color[1:])
        self.icon(ico, 254, y + 19, 20, color)
        self.text(297, y + 6, 305, 23, name, 15, DIM if lock else TEXT, True)
        self.text(297, y + 29, 420, 21, desc, 13, DIM if lock else SUB)

    def toggle(self, y, k, ic, desc, color=MINT):
        locked = (k in HOST_ONLY_KEYS and self.guest()) or (k in MARKERS and not self.can_explore())
        self.row(y, ic, NAMES[k], desc, color, k, locked)
        if k in HOST_ONLY_KEYS:
            self.icon("lock" if locked else "room", 663, y + 22, 14, GOLD)
            self.text(683, y, 69, 58, "仅房主", 12, GOLD)
        if self.hot(k):
            self.cap(774, y + 17, 66, self.hot(k))
        value = self.prefs[k] if k in self.prefs else self.cfg[k]
        self.switch(k, 870, y + 17, value, locked)

    def slider(self, y, k, ic, desc, color=BLUE):
        self.row(y, ic, NAMES[k], desc, color)
        lo, hi, step = LIMITS[k]
        v = self.cfg[k]
        rate = ((v or lo) - lo) / (hi - lo)
        hot = self.control("slide:" + k, 600, y + 5, 232, 48)
        self.box(615, y + 27, 202, 4, 2, "#42b3cbe4")
        if rate > 0:
            self.box(615, y + 27, 202 * rate, 4, 2, MINT)
        x = 615 + 202 * rate
        self.box(x - 10, y + 19, 20, 20, 10, "#455c73" if hot else "#283b51", "#8ba8c9db")
        r = 7 if hot else 5
        self.box(x - r, y + 29 - r, r * 2, r * 2, r, MINT)
        label = ("默认" if not v else f"{v}°") if k.endswith("_fov") else f"{v:g}×"
        if k == "explore_range":
            label = f"{v:g} m"
        hot = self.control("orig:" + k, 849, y + 13, 65, 32)
        self.box(849, y + 13, 65, 32, 8, "#29ffffff" if hot else "#28091422", BORDER)
        self.text(849, y + 13, 65, 32, label, 14, MINT if v != DEFAULT_CONFIG[k] else TEXT, True, CENTER)

    def section(self, y, title, note=""):
        self.text(232, y, 240, 34, title, 16, TEXT, True)
        self.text(470, y, 462, 34, note, 13, SUB, False, RIGHT)

    def characters(self):
        self.hero()
        self.tabs(["老鼠", "厨师"], self.role)
        self.button(
            "revive",
            818,
            219,
            116,
            36,
            "一键复活  " + self.hot("revive"),
            False,
            self.state.get("role") in ("RatController", "GhostController") and not self.pending,
        )
        if self.role == 0:
            self.toggle(270, "rat_god", "god", "保持生命值，解除中毒和眩晕", MINT)
            self.toggle(334, "rat_sprint", "bolt", "冲刺时保持体力充足", BLUE)
            self.toggle(398, "rat_hunger", "food", "将饱食度维持在 100%", GOLD)
            self.slider(462, "rat_speed", "speed", "移动与加速度  ·  " + self.hot("speed"), LILAC)
            self.slider(526, "rat_jump", "jump", "调节起跳力度，飞行时建议使用默认值", MINT)
            self.slider(590, "rat_interact", "reach", "调节可以操作物品的距离", BLUE)
        else:
            self.slider(270, "chef_speed", "speed", "行走和蹲伏加速度  ·  " + self.hot("speed"), LILAC)
            self.slider(334, "chef_grab", "reach", "调节抓取和操作机关的距离")
            self.slider(398, "chef_fov", "eye", "调整厨师视野范围", MINT)
            self.toggle(462, "sync_speed", "link", "开启后，修改任一角色的移速会同步到另一角色", BLUE)
            self.toggle(526, "flight", "fly", "空格上升，Ctrl 下降，松开悬停", LILAC)
            self.toggle(590, "follow", "person", "操控角色变化时切换到对应页面", GOLD)

    def flight_page(self):
        self.hero()
        self.section(
            219,
            "飞行控制",
            (
                "飞行中"
                if self.state.get("flying")
                else ("等待可用角色" if self.cfg["flight"] else "老鼠和厨师可用")
            ),
        )
        self.toggle(266, "flight", "fly", "启用后松开升降键即可悬停，关闭后恢复重力")
        self.slider(330, "fly_rate", "speed", "低速适合室内，高速适合开阔区域", BLUE)
        self.toggle(394, "fly_smooth", "spark", "起步缓加速，松开后快速刹停", LILAC)
        self.toggle(458, "fly_boost", "bolt", "按住 Shift 临时加速至 1.8 倍", GOLD)
        self.section(532, "操作指南")
        for i, (key, desc) in enumerate([("Space", "上升"), ("Ctrl", "下降"), ("Shift", "加速")]):
            x = 230 + i * 237
            self.box(x, 575, 229, 68, 11, "#0fe9f6ff", BORDER)
            self.cap(x + 26, 597, 80, key, True)
            self.text(x + 126, 575, 90, 68, desc, 15, TEXT, True)

    def camera(self):
        self.hero()
        self.section(220, "视野角度", "仅对相应视角生效")
        self.slider(266, "rat_fov", "eye", "冲刺时额外增加 10°，上限为 120°", MINT)
        self.slider(330, "third_fov", "camera", "调整第三人称视野范围", LILAC)
        self.slider(394, "chef_fov", "chef", "调整厨师视野范围", GOLD)
        self.slider(458, "free_fov", "fly", "用于测试模式的自由镜头", BLUE)
        self.toggle(522, "steady", "monitor", "减少老鼠移动、跳跃和落地时的镜头晃动", MINT)
        self.toggle(586, "test_mode", "spark", "开启后可切换自由镜头", LILAC)
        self.button(
            "free_cam",
            542,
            598,
            180,
            34,
            "切换镜头  " + self.hot("free_cam"),
            False,
            bool(self.state and self.cfg["test_mode"]),
        )

    def room(self):
        self.hero()
        s = self.state
        self.section(
            215,
            "房间选项",
            f"玩家  {s.get('players','—')}     老鼠  {s.get('rats','—')}     厨师  {s.get('chefs','—')}",
        )
        self.toggle(
            256,
            "test_mode",
            "spark",
            "客人仅使用本地镜头" if self.guest() else "解锁自由视角与角色切换，会影响死亡和饥饿判定",
            LILAC,
        )
        self.toggle(320, "cage_instant", "clock", "将开笼互动时间缩短到 0.05 秒", GOLD)
        enable = bool(self.can_end() and not self.pending)
        self.section(394, "对局结算", "仅房主可在对局中操作")
        for i, (key, ic, desc, col) in enumerate(
            [
                (
                    "goals",
                    "check",
                    "派对模式直接判定老鼠胜利" if s.get("mode") == 2 else "清零剩余评分，交给游戏判定胜负",
                    MINT,
                ),
                ("rats", "flag", "以老鼠完成目标的结果结束本局", BLUE),
                ("chef", "chef", "以老鼠被捕的结果结束本局", GOLD),
            ]
        ):
            y = 438 + i * 69
            self.row(y, ic, NAMES[key], desc, col, lock=not enable)
            self.button(key, 800, y + 12, 114, 34, "执行" if enable else "暂不可用", False, enable)

    def profiles(self):
        self.hero()
        self.section(225, "本地方案", "保存功能开关、倍率和视野设置")
        for n in range(1, 4):
            y = 275 + (n - 1) * 122
            data = self.slots.get(str(n))
            self.box(230, y, 704, 110, 14, "#11ffffff", BORDER)
            self.icon("layers", 254, y + 41, 26, [MINT, BLUE, LILAC][n - 1])
            self.text(300, y + 22, 248, 30, "方案  0" + str(n), 17, TEXT, True)
            msg = "空方案  ·  可保存当前配置"
            if data is not None:
                changes = [NAMES[k] for k in data if data[k] != DEFAULT_CONFIG[k]]
                msg = "、".join(changes) or "默认配置"
            self.text(300, y + 55, 335, 28, msg, 13, SUB)
            self.button("save:" + str(n), 670, y + 35, 119, 39, "覆盖保存" if data else "保存当前")
            self.button("load:" + str(n), 801, y + 35, 110, 39, "载入", True, data is not None)

    def task_cards(self):
        tasks = self.state.get("tasks") or {}
        ids = tasks.get("ids", [])
        for index, color in enumerate((MINT, LILAC)):
            x = 230 + index * 356
            self.box(x, 76, 348, 126, 15, "#88102638", BORDER)
            self.box(x + 16, 91, 64, 23, 7, "#18" + color[1:])
            self.text(x + 16, 91, 64, 23, f"任务  0{index+1}", 12, color, True, CENTER)
            if index >= len(ids) or ids[index] not in range(len(GOAL_INFO)):
                self.text(x + 18, 125, 300, 35, "等待任务同步" if not tasks else "暂无进行中的任务", 16, SUB)
                continue
            goal = ids[index]
            location, title, hint = GOAL_INFO[goal]
            self.text(x + 87, 90, 240, 25, location, 13, SUB, False, RIGHT)
            self.text(x + 18, 120, 312, 32, title, 19, TEXT, True)
            if goal == 2:
                self.icon("key", x + 18, 164, 17, color)
                self.text(x + 43, 156, 70, 32, "本局密码", 14, SUB)
                self.text(
                    x + 121,
                    155,
                    192,
                    32,
                    "  ".join(tasks["code"]) if tasks.get("code") else "等待同步",
                    19,
                    color,
                    True,
                )
            else:
                self.text(x + 18, 157, 315, 30, hint, 13, SUB)

    def explore(self):
        if self.cfg["show_goals"] and self.can_explore():
            self.task_cards()
        else:
            self.hero()
        local = self.guest() and not self.cfg["team_share"]
        self.toggle(
            212,
            "team_share",
            "link",
            (
                "独立使用请关闭，双方开启后可由房主代为执行"
                if self.guest()
                else "允许私人房成员请求填盘与远距吸取，仅限本局"
            ),
            BLUE,
        )
        ready = bool(
            self.can_explore()
            and not self.pending
            and self.state.get("role") == "RatController"
            and self.state.get("ratState", 0) == 0
        )
        for y, k, icon, desc, c, label in (
            (
                275,
                "sudoku",
                "key",
                (
                    "对准可填格自动填写，再按停止。未对准时看答案"
                    if local
                    else "填写最近的未完成棋盘，保留锁定数字"
                ),
                LILAC,
                "自动填" if local else "求解",
            ),
            (
                338,
                "pull_food",
                "food",
                "第一人称瞄准无毒食物，按下后等待拾取确认" if local else "吸到空手中，协作时采用房主的半径",
                GOLD,
                "拾取" if local else "吸取",
            ),
        ):
            self.row(
                y,
                icon,
                ("数独自动填写" if k == "sudoku" else "远距瞄准拾取") if local else NAMES[k],
                desc,
                c,
                lock=not ready,
            )
            if self.hot(k):
                self.cap(727, y + 17, 66, self.hot(k))
            job = self.state.get("exploreJob")
            if job:
                if job == (1 if k == "sudoku" else 2):
                    label = "停止"
                else:
                    self.button(k, 806, y + 12, 108, 34, "请稍候", True, False)
                    continue
            if k == "sudoku" and self.answer.isVisible():
                label = "收起"
            self.button(
                k,
                806,
                y + 12,
                108,
                34,
                label if ready else ("处理中" if self.pending == k else "暂不可用"),
                True,
                ready,
            )
        self.toggle(401, "show_players", "person", "青色 RAT 代表老鼠，红色 CHEF 代表厨师", MINT)
        self.toggle(464, "show_food", "food", "黄色 FOOD 为食物，红色 TOXIC 表示有毒", GOLD)
        self.toggle(527, "show_goals", "flag", "显示任务位置与提示，保险箱任务额外显示密码", LILAC)
        self.slider(
            590,
            "explore_range",
            "reach",
            "标记与独立拾取距离  ·  5 到 100 米" if self.guest() else "标记与吸取范围  ·  5 到 100 米",
            BLUE,
        )

    def settings(self):
        self.tabs_at_top()
        if self.pane == 0:
            self.section(149, "窗口与控制")
            self.toggle(194, "pin", "pin", "让面板始终显示在游戏上方")
            self.toggle(258, "glass", "layers", "通过桌面合成显示模糊背景，关闭后使用实色", BLUE)
            self.toggle(322, "notify", "monitor", "面板隐藏时，显示短暂的操作反馈", LILAC)
            self.toggle(386, "follow", "person", "老鼠与厨师切换时自动跟随", GOLD)
            self.toggle(450, "sync_speed", "link", "同步修改老鼠和厨师的移动速度倍率", BLUE)
            self.toggle(514, "key_on", "key", "关闭后仍可使用 Home 显示或隐藏面板", MINT)
            self.text(
                233,
                593,
                660,
                34,
                "Rat Game Trainer   /   v"
                + VERSION
                + "     ·     "
                + ("Acrylic" if self.glass else "深色背景"),
                13,
                DIM,
            )
        else:
            self.section(133, "功能快捷键", "单击按键后按字母或数字，重复按键自动交换")
            self.row(176, "key", "显示 / 隐藏面板", "全局快捷键，按 Esc 也可隐藏面板", MINT)
            self.cap(819, 193, 87, "Home", True)
            for i, k in enumerate(self.keys):
                x, y = 230 + (i % 3) * 237, 248 + (i // 3) * 69
                self.box(x, y, 230, 58, 10, "#11ffffff", BORDER)
                self.text(x + 14, y, 122, 58, NAMES[k], 14, TEXT, True)
                self.button("bind:" + k, x + 137, y + 12, 81, 34, "Alt + " + self.keys[k])
            self.button("defaults", 796, 612, 138, 36, "还原默认按键")

    def tabs_at_top(self):
        for i, t in enumerate(["常规", "快捷键"]):
            self.button("tab:" + str(i), 230 + 110 * i, 82, 103, 38, t, i == self.pane)

    def dialog(self):
        self.controls.clear()
        self.box(0, 0, W, H, 16, "#a3080f1d")
        self.box(245, 244, 472, 214, 18, "#202e44", "#546988aa")
        if self.capture:
            title = "设置快捷键  ·  " + NAMES[self.capture]
            note = "按任意字母或数字，与 Alt 组合使用。按 Esc 取消。"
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
        self.text(274, 269, 418, 38, title, 20, TEXT, True)
        self.text(274, 319, 420, 35, note, 14, SUB)
        self.button("cancel", 573 if self.capture else 448, 388, 112, 40, "取消")
        if not self.capture:
            self.button("confirm", 573, 388, 112, 40, "确认", True)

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
            [
                self.characters,
                self.flight_page,
                self.camera,
                self.room,
                self.profiles,
                self.settings,
                self.explore,
            ][self.page]()
            if self.modal or self.capture:
                self.dialog()
            if self.focus_id in self.controls:
                p.setPen(QPen(QColor(MINT), 1.5))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(self.controls[self.focus_id].adjusted(1, 1, -1, -1), 8, 8)
            self.box(0.75, 0.75, W - 1.5, H - 1.5, 16, "#00000000", "#4eb2cbe8")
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
