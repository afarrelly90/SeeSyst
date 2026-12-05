"""Game awareness: what is in the foreground, whether it is a game, and per-session summaries.

Detection is a local heuristic and stores only the executable name (never the
path, window title or user name):
  * the executable lives in a known game-library folder (Steam, Epic, GOG,
    Xbox, Battle.net, EA, Ubisoft, Riot...), or
  * its window covers the whole monitor (fullscreen or borderless), it is not
    a known desktop app (browser, video player, office...), and the GPU is busy.

A session starts when a game is detected and ends after GAP_SECONDS without
it. Sessions shorter than MIN_SESSION_SECONDS are discarded. Each finished
session is stored with a mergeable summary (telemetry_statistics format), so
the UI can say "During game.exe last night the GPU was at 95%+ for 80% of the time".
"""
import json
import logging
import sys

import psutil

from app.services.telemetry_statistics import METRICS, add_sample, numeric

logger = logging.getLogger(__name__)

GAP_SECONDS = 30
MIN_SESSION_SECONDS = 120
FULLSCREEN_GPU_MIN = 30
SESSION_RETENTION_DAYS = 365

GAME_PATH_MARKERS = (
    "\\steamapps\\common\\", "\\epic games\\", "\\gog games\\", "\\gog galaxy\\games\\",
    "\\xboxgames\\", "\\riot games\\", "\\battle.net\\", "\\blizzard\\", "\\ea games\\",
    "\\electronic arts\\", "\\ubisoft game launcher\\games\\", "\\ubisoft\\", "\\rockstar games\\",
    "\\origin games\\", "\\amazon games\\library\\", "\\bethesda.net launcher\\games\\",
    "\\hoyoplay\\games\\", "\\wargaming.net\\games\\",
)
# Launchers and desktop apps that are often fullscreen but are not games.
NOT_GAMES = {
    "explorer.exe", "chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "opera_gx.exe", "brave.exe",
    "vivaldi.exe", "iexplore.exe", "arc.exe", "vlc.exe", "mpc-hc.exe", "mpc-hc64.exe", "mpc-be64.exe",
    "potplayer.exe", "potplayermini64.exe", "wmplayer.exe", "microsoft.media.player.exe", "video.ui.exe",
    "netflix.exe", "spotify.exe", "powerpnt.exe", "winword.exe", "excel.exe", "outlook.exe",
    "teams.exe", "ms-teams.exe", "zoom.exe", "discord.exe", "obs64.exe", "obs32.exe",
    "steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe", "galaxyclient.exe", "battle.net.exe",
    "eadesktop.exe", "upc.exe", "riotclientservices.exe", "xboxpcapp.exe", "gamebar.exe",
    "seesyst.exe", "python.exe", "pythonw.exe", "applicationframehost.exe", "searchhost.exe",
    "shellexperiencehost.exe", "startmenuexperiencehost.exe", "lockapp.exe", "textinputhost.exe",
    "taskmgr.exe", "mstsc.exe", "code.exe", "devenv.exe", "photoshop.exe", "premiere pro.exe",
    "resolve.exe", "blender.exe", "plex.exe", "kodi.exe",
}


def is_game(name, exe_path, fullscreen, gpu_load):
    name = (name or "").lower()
    if not name or name in NOT_GAMES:
        return False
    path = (exe_path or "").lower().replace("/", "\\")
    if any(marker in path for marker in GAME_PATH_MARKERS):
        return True
    return bool(fullscreen) and numeric(gpu_load) and gpu_load >= FULLSCREEN_GPU_MIN


def _foreground_window():
    """(pid, covers_monitor) for the foreground window, or (None, False)."""
    if sys.platform != "win32":
        return None, False
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None, False
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return pid.value or None, False

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    monitor = user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return pid.value or None, False
    screen = info.rcMonitor
    covers = (rect.left <= screen.left and rect.top <= screen.top
              and rect.right >= screen.right and rect.bottom >= screen.bottom)
    return pid.value or None, covers


def foreground_app(gpu_load=None, window_reader=_foreground_window):
    """{'foreground_app': 'name.exe' | None, 'game_active': 0 | 1}. Never raises."""
    try:
        pid, fullscreen = window_reader()
        if not pid:
            return {"foreground_app": None, "game_active": 0}
        process = psutil.Process(pid)
        name = process.name()
        try:
            exe = process.exe()
        except (psutil.AccessDenied, psutil.ZombieProcess, OSError):
            exe = ""
        return {"foreground_app": name, "game_active": int(is_game(name, exe, fullscreen, gpu_load))}
    except Exception:
        return {"foreground_app": None, "game_active": 0}


def initialize_history(connection):
    connection.execute("""CREATE TABLE IF NOT EXISTS game_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT, app TEXT NOT NULL,
        start_ts INTEGER NOT NULL, end_ts INTEGER NOT NULL,
        sample_count INTEGER NOT NULL, summary TEXT NOT NULL)""")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_game_sessions_start ON game_sessions (start_ts)")


class SessionTracker:
    """Feeds on each sample; returns a finished session dict when one ends."""

    def __init__(self):
        self.current = None

    def reset(self):
        self.current = None

    def observe(self, timestamp, stats):
        finished = None
        app = stats.get("foreground_app") if stats.get("game_active") == 1 else None
        current = self.current
        if current is not None and (app not in (None, current["app"]) or timestamp - current["last_ts"] > GAP_SECONDS):
            finished = self.finish()
        if app is not None:
            if self.current is None:
                self.current = {"app": app, "start_ts": timestamp, "last_ts": timestamp, "summary": {}}
            self.current["last_ts"] = timestamp
            values = {key: stats.get(source) for key, (source, *_rest) in METRICS.items()}
            add_sample(self.current["summary"], timestamp, values)
        return finished

    def finish(self):
        session, self.current = self.current, None
        if session is None or session["last_ts"] - session["start_ts"] < MIN_SESSION_SECONDS:
            return None
        return session


def save_session(connection, session):
    if not session:
        return
    connection.execute(
        "INSERT INTO game_sessions (app, start_ts, end_ts, sample_count, summary) VALUES (?,?,?,?,?)",
        (session["app"][:120], int(session["start_ts"]), int(session["last_ts"]),
         int(session["summary"].get("sample_count", 0)),
         json.dumps(session["summary"], separators=(",", ":"))))


def _fraction(part, whole):
    return round(part / whole, 4) if whole else None


def describe(summary):
    """Headline numbers for one session (or a merged set of game samples)."""
    metrics = summary.get("metrics", {})
    paired = summary.get("paired_load", {})

    def avg(key):
        item = metrics.get(key, {})
        return round(item["sum"] / item["count"], 1) if item.get("count") else None

    def peak(key):
        item = metrics.get(key, {})
        return item.get("max") if item.get("count") else None

    def share_at_or_above(key, threshold):
        item = metrics.get(key, {})
        count = item.get("count", 0)
        if not count:
            return None
        high = sum(n for bucket, n in item.get("histogram", {}).items() if float(bucket) >= threshold)
        return _fraction(high, count)

    def flag_share(key):
        item = metrics.get(key, {})
        return _fraction(item.get("high_count", 0), item.get("count", 0))

    return {
        "samples": summary.get("sample_count", 0),
        "gpu_avg": avg("gpu_usage"), "gpu_busy_share": share_at_or_above("gpu_usage", 95),
        "cpu_avg": avg("cpu_usage"), "busiest_core_avg": avg("cpu_core_max"),
        "busiest_core_maxed_share": share_at_or_above("cpu_core_max", 95),
        "cpu_bound_share": _fraction(paired.get("core_busy_gpu_lower", 0), paired.get("core_count", 0)),
        "gpu_bound_share": _fraction(paired.get("gpu_busy_cpu_lower", 0), paired.get("count", 0)),
        "vram_peak": peak("gpu_memory_usage"), "ram_peak": peak("ram_usage"),
        "cpu_temp_peak": peak("cpu_temp"), "gpu_temp_peak": peak("gpu_temp"),
        "gpu_power_limited_share": flag_share("gpu_power_limited"),
        "gpu_thermal_limited_share": flag_share("gpu_thermal_limited"),
        "cpu_tjmax_headroom_min": metrics.get("cpu_tjmax_distance", {}).get("min"),
    }


def read_sessions(start, end, connection=None, limit=50):
    """Finished sessions that started in [start, end), newest first."""
    from app.services import database_service as db
    conn = connection if connection is not None else db.connect_sqlCipher()
    try:
        exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='game_sessions'").fetchone()
        if not exists:
            return []
        rows = conn.execute(
            "SELECT app, start_ts, end_ts, sample_count, summary FROM game_sessions "
            "WHERE start_ts >= ? AND start_ts < ? ORDER BY start_ts DESC LIMIT ?",
            (int(start.timestamp()), int(end.timestamp()), int(limit))).fetchall()
        sessions = []
        for app, start_ts, end_ts, count, summary in rows:
            summary = json.loads(summary)
            sessions.append({"app": app, "start_ts": start_ts, "end_ts": end_ts,
                             "minutes": round((end_ts - start_ts) / 60, 1), "samples": count,
                             "summary": summary, "headline": describe(summary)})
        return sessions
    finally:
        if connection is None:
            conn.close()


def game_statistics(statistics):
    """Headline numbers for game-only samples inside a merged range summary."""
    game = statistics.get("game") or {}
    return describe(game) if game.get("sample_count") else None

