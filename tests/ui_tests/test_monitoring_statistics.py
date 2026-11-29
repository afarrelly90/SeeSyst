from datetime import datetime, timedelta

from app.pages.monitoring_page import StatsPage


class Curve:
    def setData(self, xs, ys):
        self.xs, self.ys = xs, ys


def test_window_average_uses_observations_before_peak_downsampling():
    page = StatsPage.__new__(StatsPage)
    page.time_window_minutes = 720
    now = datetime.now()
    observations = [(now - timedelta(seconds=300 - index * 3), 100 if index % 2 else 0)
                    for index in range(100)]
    line, average, peak = Curve(), Curve(), Curve()
    page.plot_series(observations, line, "cpu_usage", avg_curve=average, peak_curve=peak)
    assert len(line.ys) < len(observations)
    assert average.ys == [50, 50]
    assert peak.ys == [100, 100]
