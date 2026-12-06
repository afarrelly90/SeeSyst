"""Small, quick UI animations. Every helper is safe to call on hidden widgets and costs nothing when idle."""
from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QPropertyAnimation, QVariantAnimation
from PySide6.QtWidgets import QGraphicsOpacityEffect

from app.services.settings_service import app_settings

VALUE_MS = 260
FADE_MS = 150


def animations_enabled():
    try:
        value = app_settings().value("ui/animations", True)
    except Exception:
        return True
    if isinstance(value, str):
        return value.strip().lower() not in {"0", "false", "no", "off"}
    return bool(value)


def smooth_values(widget, duration=VALUE_MS):
    """Make widget.setValue glide to each new value instead of jumping.

    The widget's own setter is kept and called with the in-between values, so any
    progress bar or gauge with a numeric setValue works. Hidden widgets jump straight
    to the new value, so background updates never run animations.
    """
    if getattr(widget, "_smooth_values", False):
        return widget
    original = widget.setValue
    animation = QVariantAnimation(widget)
    animation.setDuration(duration)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    state = {"shown": None}

    def show(value):
        state["shown"] = float(value)
        original(int(round(value)))

    animation.valueChanged.connect(show)

    def set_value(value):
        try:
            target = float(value)
        except (TypeError, ValueError):
            animation.stop()
            original(value)
            return
        animation.stop()
        start = state["shown"]
        if start is None or not widget.isVisible() or not animations_enabled() or abs(target - start) < 0.5:
            show(target)
            return
        animation.setStartValue(start)
        animation.setEndValue(target)
        animation.start()

    widget.setValue = set_value
    widget._smooth_values = True
    widget._smooth_animation = animation
    return widget


def fade_in(widget, duration=FADE_MS):
    """Fade a page in. The effect is removed afterwards so it never slows normal drawing."""
    if widget is None or not animations_enabled() or widget.graphicsEffect() is not None:
        return None
    effect = QGraphicsOpacityEffect(widget)
    effect.setOpacity(0.0)
    widget.setGraphicsEffect(effect)
    animation = QPropertyAnimation(effect, b"opacity", widget)
    animation.setDuration(duration)
    animation.setStartValue(0.0)
    animation.setEndValue(1.0)
    animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    def finish():
        if widget.graphicsEffect() is effect:
            widget.setGraphicsEffect(None)

    animation.finished.connect(finish)
    animation.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
    return animation
