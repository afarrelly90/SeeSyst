# app/services/utils.py
# shared utility helpers used across services and pages
from datetime import datetime, timedelta
from PySide6.QtCore import QObject, QEvent
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMessageBox


def hover_tip_allowed(widget):
    """Never show chart tooltips outside a visible, active application window."""
    try:
        window = widget.window()
        return widget.isVisible() and window.isVisible() and not window.isMinimized() and window.isActiveWindow()
    except (AttributeError, RuntimeError):
        return False


def show_inline_status(widget, message, timeout=10000):
    """Record feedback in the existing window without creating or restoring UI."""
    try:
        window = widget.window()
        status = window.statusBar()
        status.showMessage(message, timeout)
    except (AttributeError, RuntimeError):
        pass


def avg(values):
    if not values:
        return None
    return sum(values) / len(values)


def safe_max(a, b):
    vals = [v for v in (a, b) if v is not None]
    if not vals:
        return None
    return max(vals)


def to_datetime(ts):
    if isinstance(ts, datetime):
        return ts
    if isinstance(ts, (int, float)):
        parsed = epoch_to_datetime(ts)
        return parsed if parsed is not None else datetime.now()
    if isinstance(ts, str):
        parsed = parse_ts(ts, "%Y-%m-%d %H:%M:%S")
        if parsed is None:
            parsed = parse_ts(ts, "%d/%m/%Y %H:%M")
        if parsed is not None:
            return parsed
        try:
            return datetime.fromisoformat(ts)
        except ValueError:
            return datetime.now()
    return datetime.now()


def size_fmt(size_bytes):
    size_bytes = int(size_bytes or 0)
    if size_bytes >= 1024 ** 3:
        return f"{size_bytes / (1024 ** 3):.2f} GB"
    if size_bytes >= 1024 ** 2:
        return f"{size_bytes / (1024 ** 2):.2f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.2f} KB"
    return f"{size_bytes} B"


def parse_ts(ts_str, fmt="%d/%m/%Y %H:%M"):
    if isinstance(ts_str, datetime):
        return ts_str
    try:
        return datetime.strptime(ts_str, fmt)
    except (ValueError, TypeError):
        return None


def epoch_to_datetime(epoch_ts):
    if isinstance(epoch_ts, datetime):
        return epoch_ts
    try:
        return datetime.fromtimestamp(float(epoch_ts))
    except (ValueError, TypeError, OSError):
        return None


def format_metric(value, unit, temp_formatter=None):
    if not isinstance(value, (int, float)):
        return "Unavailable"

    numeric_value = float(value)
    if unit == "temp":
        if temp_formatter is not None:
            return temp_formatter(numeric_value)
        return f"{numeric_value:.1f}C"

    if unit == "percent":
        return f"{numeric_value:.1f}%"

    return f"{numeric_value:.1f}"


def get_greeting_message():
    now = datetime.now()
    hour = now.hour
    weekday = now.strftime("%A")
    if 0 <= hour < 12:
        greeting = "Good Morning"
    elif 12 <= hour < 17:
        greeting = "Good Afternoon"
    else:
        greeting = "Good Evening"

    return f"{greeting} - Happy {weekday}!"





def configure_plot_widget_rendering(plot_widget, downsampling_mode="peak"):
    plot_widget.setDownsampling(auto=False, mode=downsampling_mode)
    plot_widget.setClipToView(True)


def configure_plot_curve_rendering(curve, downsampling_method="peak"):
    curve.setDownsampling(auto=False, method=downsampling_method)
    curve.setClipToView(True)


def max_plot_points(minutes):
    if minutes <= 30:
        return 180
    if minutes <= 120:
        return 140
    if minutes <= 360:
        return 100
    return 72


def downsample_series_points(values, target_count):
    if target_count <= 0 or len(values) <= target_count:
        return values

    first_ts = values[0][0]
    last_ts = values[-1][0]
    if not isinstance(first_ts, datetime) or not isinstance(last_ts, datetime):
        return values

    span_seconds = max(1.0, (last_ts - first_ts).total_seconds())
    bucket_seconds = max(1, int(round(span_seconds / target_count)))

    buckets = {}
    epoch = datetime(1970, 1, 1)

    for ts, value in values:
        if not isinstance(ts, datetime) or not isinstance(value, (int, float)):
            continue
        bucket_index = int(((ts - epoch).total_seconds()) // bucket_seconds)
        buckets.setdefault(bucket_index, []).append((ts, float(value)))

    compact = []
    for bucket_index in sorted(buckets):
        segment = buckets[bucket_index]
        midpoint_ts = epoch + timedelta(seconds=(bucket_index * bucket_seconds) + (bucket_seconds / 2))
        peak_value = max(v for _, v in segment)
        compact.append((midpoint_ts, peak_value))

    return compact


class MessageBoxIconFilter(QObject):
    def __init__(self, app):
        super().__init__(app)
        self.app_ref = app

    def eventFilter(self, obj, event):
        if isinstance(obj, QMessageBox) and event.type() in (
            QEvent.Type.Show,
            QEvent.Type.ShowToParent,
            QEvent.Type.Polish,
        ):
            app_icon = self.app_ref.windowIcon() if hasattr(self.app_ref, "windowIcon") else QIcon()
            if isinstance(app_icon, QIcon) and not app_icon.isNull():
                obj.setWindowIcon(app_icon)

        return super().eventFilter(obj, event)


def add_messageBox_sync(app):
    if app is None or not hasattr(app, "installEventFilter"):
        return None

    icon_filter = MessageBoxIconFilter(app)
    app.installEventFilter(icon_filter)
    setattr(app, "message_box_icon_filter", icon_filter)
    return icon_filter


PLOT_AXIS_COLOR = "#8c96a6"


def apply_neutral_plot_theme(plot_widget, grid_alpha=0.15):
    """Transparent plot on a neutral axis colour, so charts follow whichever card or theme they sit on."""
    import pyqtgraph as pg

    plot_widget.setBackground(None)
    plot_widget.showGrid(x=False, y=True, alpha=grid_alpha)
    for axis_name in ("left", "bottom"):
        axis = plot_widget.getAxis(axis_name)
        axis.setPen(pg.mkPen(PLOT_AXIS_COLOR, width=1))
        axis.setTextPen(pg.mkPen(PLOT_AXIS_COLOR))
