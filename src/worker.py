#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-only
"""
Rat Game 修改器 (外部 Trainer)
- 通过 Frida 挂载到 "Rat Game.exe"
- Frida agent 用 Mono 嵌入 API 在运行时解析 GameManager / PlayerController / RatController / ChefController
- 自动识别 房主 / 客人，并据此锁定服务端权威功能
- 不修改游戏目录中的任何原始文件
"""

import os
import sys
import time
import queue
import json
import logging
import threading
import traceback

import frida
import psutil

APP_NAME = "Rat Game 修改器"
VERSION = "2.5.0"
GAME_PROCESS_NAME = "rat game.exe"

DEFAULT_CONFIG = {
    "rat_hunger": False,
    "rat_god": False,
    "rat_sprint": False,
    "rat_speed": 1.0,
    "rat_interact": 1.0,
    "chef_speed": 1.0,
    "chef_grab": 1.0,
    "test_mode": False,
    "cage_instant": False,
    "flight": False,
    "fly_rate": 1.0,
    "fly_smooth": True,
    "fly_boost": True,
    "rat_jump": 1.0,
    "steady": False,
    "rat_fov": 0,
    "chef_fov": 0,
    "third_fov": 0,
    "free_fov": 0,
    "sync_speed": False,
    "show_players": False,
    "show_food": False,
    "team_share": False,
    "supply_share": False,
    "show_goals": False,
    "explore_range": 30,
    "radar": False,
    "traps": False,
    "alert": False,
    "alert_range": 8,
    "reticle": False,
    "carry": False,
    "sensitivity": 1.0,
    "follow_dist": 1.0,
    "free_speed": 1.0,
    "air_control": 1.0,
}

MARKERS = (
    "radar",
    "traps",
    "alert",
    "reticle",
    "show_players",
    "show_food",
    "show_goals",
    "team_share",
    "supply_share",
)
HOST_ONLY_KEYS = ("rat_hunger", "cage_instant")


# ----------------------------------------------------------------------------
# 路径 / 日志
# ----------------------------------------------------------------------------
def app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    candidates = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, name))
        candidates.append(os.path.join(meipass, "src", name))
    here = os.path.dirname(os.path.abspath(__file__))
    candidates += [
        os.path.join(here, name),
        os.path.join(here, "src", name),
        os.path.join(app_dir(), "src", name),
        os.path.join(app_dir(), name),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    raise FileNotFoundError(f"找不到资源文件 {name}（已查找: {candidates[:3]} ...）")


def setup_logging():
    log_path = os.path.join(app_dir(), "RatGameTrainer.log")
    try:
        logging.basicConfig(
            filename=log_path,
            filemode="a",
            level=logging.INFO,
            format="%(asctime)s [%(levelname)s] %(message)s",
            encoding="utf-8",
        )
    except Exception:
        try:
            log_path = os.path.join(os.environ.get("TEMP", "."), "RatGameTrainer.log")
            logging.basicConfig(
                filename=log_path,
                filemode="a",
                level=logging.INFO,
                format="%(asctime)s [%(levelname)s] %(message)s",
                encoding="utf-8",
            )
        except Exception:
            logging.basicConfig(level=logging.INFO)
    return log_path


# ----------------------------------------------------------------------------
# Frida 后台线程
# ----------------------------------------------------------------------------
class FridaWorker(threading.Thread):
    def __init__(self, events, get_config, agent_js):
        super().__init__(daemon=True, name="frida-worker")
        self.events = events
        self.get_config = get_config
        self.agent_js = agent_js
        self.cmds = queue.Queue()
        self.session = None
        self.script = None
        self.pid = None
        self.stop_flag = False
        self.last_try = 0.0
        self.last_push = 0.0
        self.sent = None
        self.last_err = ""
        self.last_err_emit = 0.0

    # ---- 外部接口 ----
    def post(self, kind, *args):
        self.cmds.put((kind, args))

    def stop(self):
        self.stop_flag = True
        self.cmds.put(("shutdown", ()))

    # ---- helpers ----
    def _find_pid(self):
        if psutil is None:
            return None
        try:
            for p in psutil.process_iter(["pid", "name"]):
                try:
                    if (p.info.get("name") or "").lower() == GAME_PROCESS_NAME:
                        return p.info["pid"]
                except Exception:
                    continue
        except Exception:
            pass
        return None

    @staticmethod
    def _pid_alive(pid):
        if psutil is None or pid is None:
            return False
        try:
            p = psutil.Process(pid)
            return p.is_running() and (p.name() or "").lower() == GAME_PROCESS_NAME
        except Exception:
            return False

    def _on_message(self, message, data):
        try:
            mtype = message.get("type")
            if mtype == "send":
                self.events.put(("agent", message.get("payload")))
            elif mtype == "error":
                desc = message.get("stack") or message.get("description") or str(message)
                logging.error("agent JS error: %s", desc)
                self.events.put(("agent_js_error", desc))
        except Exception:
            logging.exception("on_message failed")

    def _on_destroyed(self):
        logging.info("frida script destroyed")

    def _cleanup(self):
        script, session, pid = self.script, self.session, self.pid
        self.script = None
        self.session = None
        self.pid = None
        if script is not None:
            try:
                script.exports_sync.reset_all()
            except Exception:
                pass
            try:
                script.unload()
            except Exception:
                pass
        if session is not None:
            try:
                session.detach()
            except Exception:
                pass
        if pid is not None:
            logging.info("detached pid=%s", pid)

    def _try_attach(self, pid):
        now = time.time()
        self.last_try = now
        logging.info("trying to attach pid=%s", pid)
        self.events.put(("conn", "connecting", {"pid": pid, "msg": f"正在连接 PID {pid}…"}))
        session = None
        script = None
        try:
            session = frida.attach(pid)
            try:
                dll = resource_path("RatExplore25.dll")
            except FileNotFoundError:
                dll = os.path.join(app_dir(), "RatExplore25.dll")
            script = session.create_script(
                self.agent_js.replace('"__RAT_EXPLORE_PATH__"', json.dumps(dll.replace("\\", "/")))
            )
            script.on("message", self._on_message)
            script.on("destroyed", self._on_destroyed)
            script.load()
            self.session, self.script, self.pid = session, script, pid
            self.last_push = 0.0
            self.last_err = ""
            logging.info("attached pid=%s", pid)
            self.events.put(("conn", "connected", {"pid": pid, "msg": f"已连接游戏 PID {pid}"}))
        except Exception as e:
            logging.exception("attach failed")
            if script is not None:
                try:
                    script.unload()
                except Exception:
                    pass
            if session is not None:
                try:
                    session.detach()
                except Exception:
                    pass
            msg = str(e) or e.__class__.__name__
            if msg != self.last_err or now - self.last_err_emit > 3.0:
                self.last_err = msg
                self.last_err_emit = now
                self.events.put(("conn", "error", {"pid": pid, "msg": f"连接失败：{msg}"}))

    def _maybe_attach(self, now):
        if now - self.last_try < 0.7:
            return
        pid = self._find_pid()
        if pid is None:
            # 只有第一次进入等待时发一次事件，避免刷屏（由 App 侧按状态处理）
            self.events.put(("conn_poll", "waiting", {}))
            self.last_try = now
            return
        self._try_attach(pid)

    def _push_config(self):
        now = time.time()
        current = self.get_config()
        if current == self.sent and now - self.last_push < 0.40:
            return
        self.last_push = now
        script = self.script
        if script is None:
            return
        try:
            res = script.exports_sync.set_config(current)
            self.sent = current
            if isinstance(res, dict) and res.get("ok") is False:
                if any(current[k] for k in MARKERS):
                    self.events.put(("marker_error", res.get("err") or "标记未启动"))
                else:
                    self.events.put(("agent_js_error", "set_config 失败: " + str(res.get("err"))))
        except Exception as e:
            logging.exception("push config failed")
            self._cleanup()
            self.events.put(("conn", "waiting", {"msg": f"连接中断：{e}"}))

    def _call(self, name, args, meta):
        script = self.script
        if script is None:
            self.events.put(("rpc", dict(meta, ok=False, err="未连接游戏")))
            return
        try:
            fn = getattr(script.exports_sync, name)
            res = fn(*args)
            ok = True
            err = ""
            if isinstance(res, dict) and res.get("ok") is False:
                ok = False
                err = str(res.get("err") or "操作失败")
            self.events.put(("rpc", dict(meta, ok=ok, err=err, res=res)))
        except Exception as e:
            logging.exception("rpc %s failed", name)
            self.events.put(("rpc", dict(meta, ok=False, err=str(e))))

    def _drain_cmds(self):
        while True:
            try:
                kind, args = self.cmds.get_nowait()
            except queue.Empty:
                break
            try:
                if kind == "shutdown":
                    self.stop_flag = True
                elif kind == "end_game":
                    self._call("end_game", (int(args[0]),), {"action": "end_game", "result": int(args[0])})
                elif kind == "workshop":
                    self._call("explore", (int(args[0]), self.get_config()), {"action": kind})
                elif kind in ("sudoku", "pull_food"):
                    self._call("explore", (1 if kind == "sudoku" else 2, self.get_config()), {"action": kind})
                elif kind == "free_cam":
                    self.last_push = 0.0
                    self._push_config()
                    self._call("toggle_camera", (), {"action": "free_cam"})
                elif kind == "revive":
                    self._call("revive", (), {"action": "revive"})
                elif kind == "complete_goals":
                    self._call("complete_goals", (), {"action": "complete_goals"})
                elif kind == "reset_all":
                    self._call("reset_all", (), {"action": "reset_all"})
                    self.last_push = 0.0
                elif kind == "ping":
                    self._call("ping", (), {"action": "ping"})
            except Exception:
                logging.exception("command %s failed", kind)

    def run(self):
        try:
            while not self.stop_flag:
                self._drain_cmds()
                now = time.time()
                if self.script is not None:
                    if not self._pid_alive(self.pid):
                        self._cleanup()
                        self.events.put(("conn", "waiting", {"msg": "游戏已退出，等待重新启动…"}))
                    else:
                        self._push_config()
                else:
                    self._maybe_attach(now)
                time.sleep(0.03)
        except Exception:
            logging.exception("worker crashed")
            self.events.put(("conn", "error", {"msg": "后台线程异常: " + traceback.format_exc(limit=1)}))
        finally:
            self._cleanup()


# ----------------------------------------------------------------------------
