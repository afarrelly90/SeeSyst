from datetime import datetime

import app.services.utilities as utilities


class DummyPlotWidget:
    def __init__(self):
        self.downsampling = None
        self.clip_to_view = None

    def setDownsampling(self, auto, mode):
        self.downsampling = (auto, mode)

    def setClipToView(self, value):
        self.clip_to_view = value


class DummyCurve:
    def __init__(self):
        self.downsampling = None
        self.clip_to_view = None

    def setDownsampling(self, auto, method):
        self.downsampling = (auto, method)

    def setClipToView(self, value):
        self.clip_to_view = value


def test_parse_ts_and_epoch_to_datetime_invalid_values_return_none():
    assert utilities.parse_ts("not-a-date") is None
    assert utilities.parse_ts(None) is None
    assert utilities.epoch_to_datetime("abc") is None


def test_to_datetime_handles_iso_and_fallback_now(monkeypatch):
    iso = "2026-04-09T10:30:00"
    assert utilities.to_datetime(iso) == datetime(2026, 4, 9, 10, 30, 0)

    fixed = datetime(2026, 1, 1, 0, 0, 0)

    class FakeDateTime:
        @staticmethod
        def now():
            return fixed

        @staticmethod
        def fromisoformat(_value):
            raise ValueError("bad")

        @staticmethod
        def strptime(_value, _fmt):
            raise ValueError("bad")

    monkeypatch.setattr(utilities, "datetime", FakeDateTime)
    assert utilities.to_datetime("bad value") == fixed


def test_format_metric_covers_temp_percent_and_default():
    assert utilities.format_metric(None, "percent") == "Unavailable"
    assert utilities.format_metric(42.0, "percent") == "42.0%"
    assert utilities.format_metric(42.0, "temp") == "42.0C"
    assert utilities.format_metric(42.0, "temp", temp_formatter=lambda v: f"{v:.0f} deg") == "42 deg"
    assert utilities.format_metric(42.0, "other") == "42.0"


def test_plot_rendering_helpers_set_expected_flags():
    plot = DummyPlotWidget()
    curve = DummyCurve()

    utilities.configure_plot_widget_rendering(plot, downsampling_mode="peak")
    utilities.configure_plot_curve_rendering(curve, downsampling_method="subsample")

    assert plot.downsampling == (False, "peak")
    assert plot.clip_to_view is True
    assert curve.downsampling == (False, "subsample")
    assert curve.clip_to_view is True
