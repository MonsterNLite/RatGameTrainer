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
    if k not in w.controls:
        QTest.qWait(180)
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
    # Previous versions may have assigned Alt + Z or Alt + J to older commands.
    previous_keys = {k: v for k, v in KEYS.items() if not k.startswith("tool:")}
    previous_keys.update(flight="Z", steady="J")
    w.store.write_text(json.dumps(dict(keys=previous_keys, slots={}, prefs={})), encoding="utf8")
    w.read_prefs()
    assert w.keys["flight"] == "Z" and w.keys["steady"] == "J"
    assert len(set(w.keys.values())) == len(KEYS)
    old_keys = {k: v for k, v in KEYS.items() if k not in ("radar", "traps", "reticle")}
    old_keys.update(steady="M", flight="N", normal="P")
    w.store.write_text(json.dumps(dict(keys=old_keys, slots={}, prefs={})), encoding="utf8")
    w.read_prefs()
    assert w.keys["steady"] == "M" and w.keys["flight"] == "N" and w.keys["normal"] == "P"
    assert len(set(w.keys.values())) == len(KEYS) == 24
    w.keys = KEYS.copy()
    click("carry")
    click("slide:air_control")
    assert w.cfg["carry"] and w.cfg["air_control"] != 1
    click("normal")
    assert not w.cfg["carry"] and w.cfg["air_control"] == 1
    click("nav:2")
    for k in ("sensitivity", "free_speed", "follow_dist", "rat_fov"):
        click("slide:" + k)
        assert w.cfg[k] != DEFAULT_CONFIG[k]
        click("orig:" + k)
        assert w.cfg[k] == DEFAULT_CONFIG[k]
    click("nav:0")
    click("rat_god")
    assert w.cfg["rat_god"]
    click("slide:rat_speed")
    assert w.cfg["rat_speed"] == 3
    click("nav:1")
    click("flight")
    assert w.cfg["flight"]
    click("nav:4")
    click("save:1")
    QTest.qWait(220)
    w.notice = ""
    w.grab().save("previews/profiles25.png")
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
    for key in ("show_players", "show_goals", "show_food"):
        click(key)
    click("nav:8")
    for k in ("alert_range", "explore_range"):
        click("slide:" + k)
        assert w.cfg[k] != DEFAULT_CONFIG[k]
        click("orig:" + k)
    for key in ("radar", "traps", "alert", "reticle"):
        click(key)
        assert w.cfg[key]
    w.receive(
        (
            "agent",
            dict(
                s,
                privateRoom=True,
                scout={
                    "alert": "右前   捕鼠夹   6.2米",
                    "dots": [
                        [1, -37, -24],
                        [1, -13, 63],
                        [1, 54, 46],
                        [2, -58, 25],
                        [3, 15, -14],
                        [3, -71, 43],
                        [5, 66, -48],
                        [5, 40, -57],
                        [5, 48, -64],
                        [4, -8, -72],
                        [4, 62, 8],
                    ],
                },
            ),
        )
    )
    w.notice = ""
    QTest.qWait(250)
    w.grab().save("previews/radar25.png")
    click("nav:6")
    assert w.cfg["show_food"] and w.cfg["show_players"] and w.cfg["show_goals"]
    w.notice = ""
    w.receive(
        (
            "agent",
            dict(
                s,
                privateRoom=True,
                tasks={"ids": [2, 1], "code": "7163", "hints": ["保险箱   7163", "剪线   蓝 → 红 → 紫"]},
            ),
        )
    )
    w.repaint()
    QTest.qWait(250)
    w.grab().save("previews/member25.png")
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
    assert all(w.cfg[k] for k in ("show_food", "show_goals", "show_players"))
    click("sudoku")
    assert w.modal == "sudoku"
    click("cancel")

    class FakeWorker:
        def __init__(self):
            self.commands = []

        def post(self, k, *args):
            self.commands.append((k, *args) if args else k)

    w.worker = FakeWorker()
    click("sudoku")
    click("confirm")
    assert w.worker.commands == ["sudoku"]
    w.receive(("rpc", dict(ok=True, action="sudoku", res=dict(msg="OK"))))
    click("pull_food")
    assert w.worker.commands == ["sudoku", "pull_food"]
    w.receive(("rpc", dict(ok=True, action="pull_food", res=dict(msg="OK"))))
    w.worker = None
    w.notice = ""
    click("nav:7")
    QTest.qWait(220)
    w.grab().save("previews/travel25.png")
    assert "tool:30" in w.controls and "tool:31" not in w.controls
    w.receive(("agent", dict(s, privateRoom=True, isServer=True, points=3)))
    w.repaint()
    assert "tool:31" in w.controls and "tool:32" in w.controls
    w.worker = FakeWorker()
    click("tool:31")
    assert w.worker.commands == [("workshop", 31)]
    w.receive(("rpc", dict(ok=True, action="workshop", res=dict(msg="OK"))))
    w.worker = None
    w.notice = ""
    click("tab:1")
    click("item:3")
    QTest.qWait(210)
    w.grab().save("previews/items25.png")
    assert "tool:63" in w.controls and "tool:73" in w.controls
    click("tab:2")
    click("tool:42")
    assert w.modal == "batch:42"
    click("cancel")
    QTest.qWait(210)
    w.grab().save("previews/food25.png")
    w.receive(("agent", dict(s, privateRoom=True)))
    w.repaint()
    assert "tool:38" in w.controls and "tool:41" not in w.controls
    assert "tool:42" not in w.controls and "tool:40" not in w.controls
    w.receive(("agent", dict(s, privateRoom=True, role="ChefController")))
    w.repaint()
    assert "tool:40" in w.controls and "tool:38" not in w.controls
    w.receive(("agent", dict(s, privateRoom=True)))
    w.repaint()
    click("tab:1")
    assert "tool:63" not in w.controls and "tool:73" in w.controls
    click("supply_share")
    assert w.modal == "supply_share"
    click("confirm")
    assert w.cfg["supply_share"] and not w.cfg["team_share"]
    w.save_slot("2")
    assert not w.slots["2"]["supply_share"]
    w.worker = FakeWorker()
    click("tool:63")
    assert w.worker.commands == [("workshop", 63)]
    w.receive(("rpc", dict(ok=True, action="workshop", res=dict(msg="OK"))))
    w.worker = None
    w.receive(("agent", dict(s, privateRoom=True, state=4)))
    assert not w.cfg["supply_share"]
    w.receive(("agent", dict(s, privateRoom=True)))
    click("nav:6")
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
    QTest.qWait(230)
    w.grab().save("previews/simulated.png")
    w.receive(("agent", dict(s, role="ChefController", roleName="厨师")))
    assert w.role == 1
    w.grab().save("previews/chef.png")
    w.receive(("conn", "waiting", {}))
    assert w.cfg == DEFAULT_CONFIG
w.close()

# The painted coordinates and hit areas must still agree on smaller screens.
small = Panel(offline=True)
small.state = dict(privateRoom=True, state=3, isServer=True, role="RatController", points=3)
small.cfg["test_mode"] = True
small.scale = 0.7
small.setFixedSize(int(W * small.scale), int(H * small.scale))
areas = set()
for page in range(len(PAGES)):
    small.page = page
    for pane in range({0: 2, 5: 2, 7: 3}.get(page, 1)):
        small.pane = pane
        small.role = pane if page == 0 else 0
        small.grab()
        for k, rect in small.controls.items():
            assert QRectF(0, 0, W, H).contains(rect), (page, pane, k)
            assert small.hit(rect.center() * small.scale) == k, (page, pane, k)
            areas.add(k)
assert all("bind:" + k in areas for k in KEYS)
assert all(k in areas or "slide:" + k in areas for k in small.cfg)
small.close()
print("UI smoke tests passed, including scaled hit testing")
