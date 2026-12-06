from PySide6.QtWidgets import QProgressBar

from app.pages.motion import smooth_values


def test_smooth_values_jumps_when_hidden_and_keeps_numeric_api(qtbot):
    bar = QProgressBar()
    qtbot.addWidget(bar)
    smooth_values(bar)
    smooth_values(bar)  # installing twice is harmless
    bar.setValue(40)
    assert bar.value() == 40
    bar.setValue(75.6)
    assert bar.value() == 76


def test_smooth_values_glides_to_the_target_when_visible(qtbot):
    bar = QProgressBar()
    qtbot.addWidget(bar)
    bar.show()
    smooth_values(bar, duration=60)
    bar.setValue(10)
    bar.setValue(90)
    assert bar.value() < 90
    qtbot.waitUntil(lambda: bar.value() == 90, timeout=1000)
