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
for page in range(6):
    w.page=page
    w.grab().save(f"previews/{page}.png")
w.pane=1
w.grab().save("previews/keys.png")
w.page=w.pane=0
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
