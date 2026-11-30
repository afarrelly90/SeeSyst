import main as main_mod
import pytest

pytestmark = pytest.mark.usefixtures("qapp")


def test_get_instance_lock_falls_back_to_script_directory(monkeypatch):
    monkeypatch.setattr(main_mod.QStandardPaths, "writableLocation", lambda _loc: "")
    monkeypatch.setattr(main_mod.os.path, "dirname", lambda _path: r"C:\Repo")
    monkeypatch.setattr(main_mod.os.path, "abspath", lambda _path: r"C:\Repo")

    created = {}
    monkeypatch.setattr(
        main_mod,
        "QLockFile",
        lambda path: created.setdefault("lock", DummyLock(path, lock_ok=True)),
    )

    lock = main_mod.get_instance_lock()

    assert lock is not None
    assert created["lock"].path == r"C:\Repo\SeeSyst.lock"


class DummyLock:
    def __init__(self, path, lock_ok=True):
        self.path = path
        self.lock_ok = lock_ok
        self.stale_time = None

    def setStaleLockTime(self, value):
        self.stale_time = value

    def tryLock(self, _timeout):
        return self.lock_ok


class DummyApp:
    def __init__(self, _argv):
        self.exec_called = False

    def exec(self):
        self.exec_called = True
        return 7


class DummyWindow:
    def __init__(self):
        self.shown = 0
        self.hidden = 0
        self.minimized = 0

    def show(self):
        self.shown += 1

    def hide(self):
        self.hidden += 1

    def showMinimized(self):
        self.minimized += 1


def test_get_instance_lock_uses_temp_location(monkeypatch):
    created = {}

    monkeypatch.setattr(
        main_mod.QStandardPaths,
        "writableLocation",
        lambda _loc: r"C:\TempDir",
    )
    monkeypatch.setattr(
        main_mod,
        "QLockFile",
        lambda path: created.setdefault("lock", DummyLock(path, lock_ok=True)),
    )

    lock = main_mod.get_instance_lock()

    assert lock is not None
    assert created["lock"].path.endswith("SeeSyst.lock")
    assert created["lock"].stale_time == 0


def test_get_instance_lock_returns_none_when_already_locked(monkeypatch):
    monkeypatch.setattr(main_mod.QStandardPaths, "writableLocation", lambda _loc: r"C:\TempDir")
    monkeypatch.setattr(main_mod, "QLockFile", lambda path: DummyLock(path, lock_ok=False))

    assert main_mod.get_instance_lock() is None


def test_main_exits_when_instance_already_running(monkeypatch):
    monkeypatch.setattr(main_mod, "QApplication", DummyApp)
    monkeypatch.setattr(main_mod, "get_instance_lock", lambda: None)

    info_calls = []
    monkeypatch.setattr(
        main_mod.QMessageBox,
        "information",
        lambda parent, title, msg: info_calls.append((parent, title, msg)),
    )

    exits = []

    def fake_exit(code):
        exits.append(code)
        raise SystemExit(code)

    monkeypatch.setattr(main_mod.sys, "exit", fake_exit)

    try:
        main_mod.main()
    except SystemExit as exc:
        assert exc.code == 0

    assert exits == [0]
    assert len(info_calls) == 1


def test_main_shows_window_in_normal_dev_launch(monkeypatch):
    monkeypatch.setattr(main_mod, "QApplication", DummyApp)
    monkeypatch.setattr(main_mod.pg, "setConfigOptions", lambda **_kwargs: None)
    monkeypatch.setattr(main_mod, "get_instance_lock", lambda: object())
    monkeypatch.setattr(main_mod, "saved_theme_mode", lambda: "light")
    monkeypatch.setattr(main_mod, "resolve_theme_name", lambda mode: "dark" if mode == "dark" else "light")

    apply_calls = []
    monkeypatch.setattr(main_mod, "apply_theme", lambda app, theme, prod: apply_calls.append((app, theme, prod)))

    window = DummyWindow()
    monkeypatch.setattr(main_mod, "MainWindow", lambda: window)
    monkeypatch.setattr(main_mod.QSystemTrayIcon, "isSystemTrayAvailable", lambda: True)

    monkeypatch.setattr(main_mod.sys, "argv", ["app.py"])
    monkeypatch.setattr(main_mod.sys, "frozen", False, raising=False)

    exits = []

    def fake_exit(code):
        exits.append(code)
        raise SystemExit(code)

    monkeypatch.setattr(main_mod.sys, "exit", fake_exit)

    try:
        main_mod.main()
    except SystemExit as exc:
        assert exc.code == 7

    assert window.shown == 1
    assert window.hidden == 0
    assert len(apply_calls) == 1
    assert apply_calls[0][1:] == ("light", False)


def test_main_hides_window_for_startup_launch_in_production(monkeypatch):
    monkeypatch.setattr(main_mod, "QApplication", DummyApp)
    monkeypatch.setattr(main_mod.pg, "setConfigOptions", lambda **_kwargs: None)
    monkeypatch.setattr(main_mod, "get_instance_lock", lambda: object())
    monkeypatch.setattr(main_mod, "saved_theme_mode", lambda: "auto")
    monkeypatch.setattr(main_mod, "resolve_theme_name", lambda mode: "dark" if mode == "auto" else mode)
    monkeypatch.setattr(main_mod, "apply_theme", lambda _app, _theme, _prod: None)

    window = DummyWindow()
    monkeypatch.setattr(main_mod, "MainWindow", lambda: window)
    monkeypatch.setattr(main_mod.QSystemTrayIcon, "isSystemTrayAvailable", lambda: True)

    monkeypatch.setattr(main_mod.sys, "argv", ["app.py", "--startup"])
    monkeypatch.setattr(main_mod.sys, "frozen", True, raising=False)

    monkeypatch.setattr(main_mod.sys, "exit", lambda code: (_ for _ in ()).throw(SystemExit(code)))

    try:
        main_mod.main()
    except SystemExit as exc:
        assert exc.code == 7

    assert window.hidden == 1
    assert window.shown == 0


@pytest.mark.parametrize("tray_available", [True, False])
def test_background_update_restart_never_brings_the_main_window_forward(monkeypatch, tray_available):
    monkeypatch.setattr(main_mod, "QApplication", DummyApp)
    monkeypatch.setattr(main_mod.pg, "setConfigOptions", lambda **_kwargs: None)
    monkeypatch.setattr(main_mod, "get_instance_lock", lambda: object())
    monkeypatch.setattr(main_mod, "saved_theme_mode", lambda: "dark")
    monkeypatch.setattr(main_mod, "resolve_theme_name", lambda _mode: "dark")
    monkeypatch.setattr(main_mod, "apply_theme", lambda *_args: None)
    window = DummyWindow()
    monkeypatch.setattr(main_mod, "MainWindow", lambda: window)
    monkeypatch.setattr(main_mod.QSystemTrayIcon, "isSystemTrayAvailable", lambda: tray_available)
    monkeypatch.setattr(main_mod.sys, "argv", ["SeeSyst.exe", "--update-background"])
    monkeypatch.setattr(main_mod.sys, "frozen", True, raising=False)
    monkeypatch.setattr(main_mod.sys, "exit", lambda code: (_ for _ in ()).throw(SystemExit(code)))
    with pytest.raises(SystemExit):
        main_mod.main()
    assert window.shown == 0
    assert window.hidden == int(tray_available)
    assert window.minimized == int(not tray_available)
