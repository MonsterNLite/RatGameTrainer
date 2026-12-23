# SPDX-License-Identifier: GPL-3.0-only
import sys
from pathlib import Path

sys.path.insert(0, "src")
from trainer import *
from PySide6.QtTest import QTest
from tempfile import TemporaryDirectory


class Background(QWidget):
    def paintEvent(self, e):
        p = QPainter(self)
        for x in range(0, W, 240):
            p.fillRect(x, 0, 240, H, QColor(["#fafaff", "#142037", "#fa4467", "#0986f1"][x // 240 % 4]))
        p.end()


app = QApplication([])
app.setQuitOnLastWindowClosed(False)
w = Panel(offline=True)
bg = Background(None, Qt.FramelessWindowHint)
bg.setGeometry(w.geometry())
bg.setWindowFlag(Qt.WindowStaysOnTopHint)
bg.show()
w.show()
w.raise_()
QTest.qWait(550)


def grab(name):
    r = w.geometry()
    w.screen().grabWindow(0, r.x(), r.y(), r.width(), r.height()).save("previews/" + name + ".png")


grab("glass")
for page in range(len(PAGES)):
    w.page = page
    w.grab().save(f"previews/{page}.png")
w.page = 5
w.pane = 1
w.grab().save("previews/keys.png")
w.page = w.pane = 0
w.update()


def click(k):
    app.processEvents()
    w.repaint()
    pt = (w.controls[k].center() * w.scale).toPoint()
    QTest.mouseClick(w, Qt.LeftButton, Qt.NoModifier, pt)
    QTest.qWait(25)


w.offline = False
w.apply_frame()
print("Home registered", w.home_registered, "acrylic", w.glass, flush=True)
# Use --shared-home if an installed instance currently owns the global shortcut.
if "--shared-home" not in sys.argv:
    assert w.home_registered


def home():
    USER.PostMessageW(wt.HWND(int(w.winId())), 0x312, 73, 0x240000)
    QTest.qWait(90)


home()
assert not w.isVisible()
home()
assert w.isVisible()
bg.hide()
with TemporaryDirectory() as d:
    w.store = Path(d) / "settings.json"
    # v2.0 user bindings survive even if they already use a new default.
    old_keys = {k: v for k, v in KEYS.items() if k not in ("sudoku", "pull_food", "show_players")}
    old_keys["flight"] = "Q"
    w.store.write_text(json.dumps(dict(keys=old_keys, slots={}, prefs={})), encoding="utf8")
    w.read_prefs()
    assert w.keys["flight"] == "Q" and w.keys["pull_food"] != "Q"
    assert len(set(w.keys.values())) == len(KEYS)
    w.keys = KEYS.copy()
    click("rat_god")
    assert w.cfg["rat_god"]
    click("slide:rat_speed")
    assert w.cfg["rat_speed"] == 3
    click("nav:1")
    click("flight")
    assert w.cfg["flight"]
    click("nav:4")
    click("save:1")
    click("reset")
    assert w.cfg == DEFAULT_CONFIG
    click("load:1")
    assert w.cfg["flight"] and w.cfg["rat_speed"] == 3
    click("nav:5")
    click("tab:1")
    click("bind:flight")
    QTest.keyClick(w, Qt.Key_R)
    assert w.keys["flight"] == "R" and w.keys["revive"] == "F"
    w.keys = KEYS.copy()
    w.read_prefs()
    assert w.keys["flight"] == "R"
    click("defaults")
    click("pin")
    assert not w.prefs["pin"]
    home()
    assert not w.isVisible()
    home()
    assert w.isVisible()
    s = dict(
        type="status",
        ready=True,
        state=3,
        stateName="对局中",
        isServer=False,
        roleName="老鼠",
        role="RatController",
        hp=88,
        hunger=67,
        sprint=100,
        chefs=1,
        rats=4,
        players=5,
    )
    w.receive(("agent", s))
    click("nav:0")
    click("rat_hunger")
    assert not w.cfg["rat_hunger"]
    click("nav:6")
    assert "sudoku" not in w.controls and "pull_food" not in w.controls
    w.act("show_players")
    assert not w.cfg["show_players"]
    w.receive(("agent", dict(s, privateRoom=True)))
    w.repaint()
    assert "sudoku" in w.controls and "pull_food" in w.controls
    for key in MARKERS:
        if key != "team_share":
            click(key)
    assert w.cfg["show_food"] and w.cfg["show_players"] and w.cfg["show_goals"]
    w.notice = ""
    w.receive(("agent", dict(s, privateRoom=True, tasks={"ids": [2, 1], "code": "7163"})))
    w.repaint()
    w.grab().save("previews/member23.png")
    click("sudoku")
    assert w.modal == "sudoku"
    click("confirm")
    assert not w.modal
    w.receive(("rpc", dict(ok=True, action="sudoku", res=dict(grid=["123456789"] * 9, msg="OK"))))
    assert w.answer.isVisible()
    click("sudoku")
    assert not w.answer.isVisible()
    click("team_share")
    assert w.modal == "team_share" and not w.cfg["team_share"]
    click("confirm")
    assert w.cfg["team_share"]
    w.save_slot("3")
    assert not w.slots["3"]["team_share"]
    w.receive(("agent", dict(s, privateRoom=True, state=4)))
    assert not any(w.cfg[k] for k in MARKERS)
    w.receive(("agent", dict(s, isServer=True, privateRoom=True)))
    w.repaint()
    click("show_players")
    click("show_food")
    click("show_goals")
    assert all(w.cfg[k] for k in MARKERS if k != "team_share")
    click("sudoku")
    assert w.modal == "sudoku"
    click("cancel")

    class FakeWorker:
        def __init__(self):
            self.commands = []

        def post(self, k):
            self.commands.append(k)

    w.worker = FakeWorker()
    click("sudoku")
    click("confirm")
    assert w.worker.commands == ["sudoku"]
    w.receive(("rpc", dict(ok=True, action="sudoku", res=dict(msg="OK"))))
    click("pull_food")
    assert w.worker.commands == ["sudoku", "pull_food"]
    w.receive(("rpc", dict(ok=True, action="pull_food", res=dict(msg="OK"))))
    w.worker = None
    w.receive(("marker_error", "模拟异常"))
    assert not any(w.cfg[k] for k in MARKERS)
    click("show_players")
    w.receive(("agent", s))
    assert all(not w.cfg[k] for k in MARKERS)
    click("nav:3")
    assert "rats" not in w.controls
    w.receive(("agent", dict(s, isServer=True)))
    click("goals")
    assert w.modal == "goals"
    click("cancel")
    click("nav:0")
    w.notice = ""
    w.glass = False
    w.grab().save("previews/simulated.png")
    w.receive(("agent", dict(s, role="ChefController", roleName="厨师")))
    assert w.role == 1
    w.grab().save("previews/chef.png")
    w.receive(("conn", "waiting", {}))
    assert w.cfg == DEFAULT_CONFIG
w.close()
print("UI smoke tests passed")
