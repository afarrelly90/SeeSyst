from PySide6.QtCore import Qt

from app.main_window import MainWindow


def build_window(monkeypatch):
    monkeypatch.setattr(MainWindow, "request_telemetry_consent", lambda self: False)
    monkeypatch.setattr(MainWindow, "telemetry_consent_granted", lambda self: False)
    return MainWindow()


def test_can_navigate_to_all_primary_pages(qtbot, monkeypatch):
    window = build_window(monkeypatch)
    qtbot.addWidget(window)

    nav_pairs = [
        (window.ui.dash_button, window.ui.dash_page),
        (window.ui.monitoring_button, window.ui.monitoring_page),
        (window.ui.cleanup_button, window.ui.cleanup_page),
        (window.ui.history_button, window.ui.history_page),
        (window.ui.analysis_button, window.ui.analysis_page),
        (window.ui.settings_button, window.ui.settings_page),
    ]

    for button, page in nav_pairs:
        qtbot.mouseClick(button, Qt.MouseButton.LeftButton)
        assert window.ui.stacked_widget.currentWidget() == page


def test_monitoring_detail_back_navigation_flow(qtbot, monkeypatch):
    window = build_window(monkeypatch)
    qtbot.addWidget(window)

    qtbot.mouseClick(window.ui.monitoring_button, Qt.MouseButton.LeftButton)
    assert window.ui.stacked_widget.currentWidget() == window.ui.monitoring_page

    details = [
        ("cpu", window.ui.cpu_detail_page, window.ui.cpu_back_button),
        ("gpu", window.ui.gpu_detail_page, window.ui.gpu_back_button),
        ("ram", window.ui.ram_detail_page, window.ui.ram_back_button),
        ("disk", window.ui.disk_detail_page, window.ui.disk_back_button),
    ]

    for detail_key, detail_page, back_button in details:
        window.monitoring_page.show_detail(detail_key)
        assert window.ui.stacked_widget.currentWidget() == detail_page

        qtbot.mouseClick(back_button, Qt.MouseButton.LeftButton)
        assert window.ui.stacked_widget.currentWidget() == window.ui.monitoring_page


def test_cleanup_page_select_actions_are_safe_on_empty_table(qtbot, monkeypatch):
    window = build_window(monkeypatch)
    qtbot.addWidget(window)

    qtbot.mouseClick(window.ui.cleanup_button, Qt.MouseButton.LeftButton)
    assert window.ui.stacked_widget.currentWidget() == window.ui.cleanup_page

    qtbot.mouseClick(window.ui.selectall_button, Qt.MouseButton.LeftButton)
    qtbot.mouseClick(window.ui.deselectall_button, Qt.MouseButton.LeftButton)

    assert window.ui.stacked_widget.currentWidget() == window.ui.cleanup_page
