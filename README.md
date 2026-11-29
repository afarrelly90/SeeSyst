# SeeSyst

SeeSyst is a desktop system monitoring and optimisation application for Windows, built with Python and PySide6 (PyQt).

It combines:
- real-time hardware telemetry using LibreHardwareMonitor,
- cleanup tools for reclaiming disk space,
- long-term trend analysis with report export,
- and historical tracking of alerts, cleanups, and analysis activity.

## Screenshots

### Dashboard
![Dashboard page](images/dashboard.png)

### Monitoring
![Monitoring page](images/monitoring.png)

### CPU Details
![CPU details page](images/cpudetails.png)

### Cleanup
![Cleanup page](images/cleanup.png)

### Analysis
![Analysis page](images/analysis.png)

## Core Features

### 1) Real-time Monitoring
- CPU, GPU, RAM, and disk usage monitoring.
- CPU and GPU temperature tracking with unit toggle (C/F).
- Fan and clock-related metrics where available from hardware sensors.
- System tray behavior for background monitoring.
- Background updates stay quiet: alerts and completion feedback appear inside the app, without automatic tray balloons or completion dialogs. Analysis refreshes are deferred while the window is minimized, and chart hover tips require a visible, active window.


### 2) Cleanup and Optimization
- Scans common Windows cleanup targets:
	- Temp directories
	- Recycle Bin
	- App cache directories
	- Log directories
- Sortable scan results with size and modified date.
- Selective cleanup with progress tracking and cancellation support.
- Cleanup actions are stored in history for auditability.


### 3) Long-term Analysis
- Analysis ranges: this hour, last 24 hours, 7 days, 30 days, 6 months, and 1 year.
- Separate utilisation, temperature, and storage charts with real timestamps, missing-data gaps, and optional visual smoothing.
- Findings show supporting evidence, observation coverage, confidence, and practical next steps.
- Statistics include sample-weighted averages, actual observed peaks, approximate 95th percentiles, and threshold-exceedance frequency.
- Comparisons with the preceding period, storage growth, available memory, and VRAM pressure where measurements are available.
- Optional AI-assisted analysis using your own provider and API key; no AWS relay is required.
- Exportable analysis reports.

![Analysis page](images/analysis.png)

### 4) History and Reporting
- Unified history view for:
	- Monitoring alerts
	- Cleanup scans and deletions
	- Analysis report exports
- Summary totals for selected time windows.

### 5) Secure Local Data Storage
- Local SQLCipher database for stats/history.
- Encryption key protected with Windows DPAPI.
- Retention and rollup logic to keep long-term daily aggregates while trimming old raw data.

## Architecture and historical data

Hardware access and telemetry persistence run in a dedicated Qt worker. The worker owns its native hardware handles and a long-lived SQLCipher connection. Local analysis loads in a separate worker pool; outdated results are discarded when filters change. Cleanup progress notifications are coalesced instead of delaying each file operation.

Raw observations are retained for **7 days** by default. Mergeable hourly statistics and event history are retained for **365 days**. Set `SEESYST_RAW_RETENTION_DAYS` and `SEESYST_RETENTION_DAYS` before launch to adjust these periods. Maintenance runs on startup and daily while monitoring. Raw observations, summaries, and the migration watermark are written transactionally.

On first launch after upgrading, existing raw observations are streamed into hourly summaries before raw retention is applied. This migration runs in the background and can take time for a large database. Existing daily-average history remains available for charting, but unknown sample counts and peaks are excluded from detailed statistics. Database-open errors preserve the database and any existing backup instead of automatically replacing them.

Coverage and time-above-threshold values are **estimates based on the nominal three-second sampling interval**. They describe monitored observations, not the computer's behaviour while the app was stopped, paused, or offline. Percentiles use histograms with 1°C or one-percentage-point bins. High utilisation or temperature is a signal to investigate, not proof of thermal throttling or a particular application's behaviour. Process attribution, confirmed throttling, and per-drive latency are not currently collected.

AI analysis remains optional. Configure **Settings > AI analysis** with Groq, OpenAI, Google Gemini, or a custom OpenAI-compatible service. Select a chat-capable model your account supports and enter your own API key. **Check key / load models** lists models without sending monitoring data. Save the settings, then use **Run AI Analysis** on the Analysis page.

Requests go directly to the selected provider's `/chat/completions` API after confirmation of the destination, model, and possible API charges. There is no SeeSyst Lambda dependency or 24-hour application cooldown. Provider rate limits and billing still apply. Chat-product subscriptions are separate from API credentials and usage.

Keys can be kept for the current session or remembered in separate Windows DPAPI-encrypted files for each provider/base URL. Keys are never written to plain settings, included in telemetry or reports, or echoed in provider-error messages. Use **Remove key** to remove a provider's saved and session key. Custom hosted services require HTTPS; unencrypted HTTP is allowed only for loopback addresses such as `localhost` (including local services without authentication). Redirects are refused so credentials are not forwarded to another destination.

Provider API formats: [Groq](https://console.groq.com/docs/openai), [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create), and [Gemini compatibility](https://ai.google.dev/gemini-api/docs/openai). Model availability depends on the provider and your account; model IDs are editable rather than tied to SeeSyst releases.

Derived telemetry and findings are sent only when you run AI analysis. Cached results are separated by provider, model, range, metric focus, and display unit; older observations are identified. Local findings and reports continue to work without an API key or internet connection.

## Development and verification

Run `python -m pytest --cov=app --cov-report=term-missing --cov-fail-under=80`. Application-flow tests isolate telemetry databases and settings from your actual monitoring data. Integration tests cover migration, transactional writes, retention, weighted statistics, background collection, filter changes, and stale AI responses.

## Tech Stack
- Python
- PySide6 (Qt desktop UI)
- LibreHardwareMonitor (via pythonnet and CLR bridge)
- Direct OpenAI-compatible AI APIs (optional)
- psutil
- pyqtgraph
- SQLCipher (sqlcipher3)
- pytest + pytest-cov + pytest-qt

## Requirements
- Windows OS (cleanup targets and DPAPI integration are Windows-centric).
- Python 3.11+ recommended.
- LibreHardwareMonitor DLL included at app/lib/LibreHardwareMonitorLib.dll.

## Credits
- LibreHardwareMonitor: https://github.com/LibreHardwareMonitor/LibreHardwareMonitor

## Author
- Aaron Farrelly (X00203931)
