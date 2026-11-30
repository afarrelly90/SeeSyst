from PySide6.QtWidgets import QMainWindow

from app.pages.resource_panel import ResourcePanel


def test_resource_updates_reuse_table_items_and_render_unknown_values_without_zero(qtbot):
    window = QMainWindow()
    panel = ResourcePanel(window)
    window.setCentralWidget(panel)
    qtbot.addWidget(window)
    window.show()
    item = panel.table.item(0, 0)
    row = dict(name="browser.exe", instances=3, cpu_percent=None, memory_bytes=1024**3, io_bps=None)
    panel.ranking.setCurrentIndex(1)
    panel.accept_snapshot(dict(timestamp=10000, by_metric={"memory": [row]}, scanned=10, unavailable=1))
    assert panel.table.item(0, 0) is item
    assert item.text() == "browser.exe (3)"
    assert panel.table.item(0, 1).text() == "—"
    assert "1,024 MiB" == panel.table.item(0, 2).text()
    assert "second sample" in panel.status.text()


def test_historical_apps_follow_focus_without_resizing_the_panel(qtbot):
    panel = ResourcePanel(historical=True)
    qtbot.addWidget(panel)
    height = panel.height()
    app = dict(name="editor.exe", average=20, peak=60, samples=3, busy_samples=1, hot_samples=2)
    history = dict(samples=5, observed_seconds=75, by_metric={"cpu": [app]})
    panel.set_history(history, "Thermals", "Last 7 days")
    assert panel.height() == height
    assert "time association" in panel.description.text()
    assert "2 hot CPU matches" == panel.table.item(0, 3).text()
    panel.set_history(history, "Storage", "Last 7 days")
    assert panel.height() == height
    assert panel.ranking.currentIndex() == 2
    assert "does not identify" in panel.description.text()


def test_legacy_history_has_no_app_attribution(qtbot):
    panel = ResourcePanel(historical=True)
    qtbot.addWidget(panel)
    panel.set_history({}, "All Metrics", "Last year")
    assert "older hardware readings have no recorded app names" in panel.status.text()
