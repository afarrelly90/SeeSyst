# SeeSyst

Current version: **1.0.5**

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
- **Highest resource usage by app**, at the bottom of Monitoring, groups processes by basename and ranks the top five CPU, memory, or process-I/O consumers. Sampling runs off the UI thread every 15 seconds, with non-blocking counter deltas and a bounded process cache. CPU is normalized across all logical CPUs. New/inaccessible readings remain unknown; memory working sets can include shared pages and process I/O can include non-disk operations. Per-app GPU attribution is not collected.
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
- At-a-glance cards show average load, memory/storage use, temperatures, and observed peaks in plain language. Detailed percentiles remain available under **Show detailed readings**.
- **What changed since last week?** compares two consecutive seven-day windows ending at the last complete hour. Changes show degrees or percentage points, with missing readings and limited monitoring clearly identified. The weekly comparison stays independent of the chart range.
- Readings update in place: focus changes reuse the loaded data; background refreshes retain the displayed results until new data is ready. Scroll position, selected findings, expanded details, chart views, and AI tabs are preserved. Usage, temperature, and storage charts use fixed-size tabs.
- Statistics include sample-weighted averages, actual observed peaks, approximate 95th percentiles, and threshold-exceedance frequency.
- Weekly comparisons, storage growth, available memory, and VRAM pressure where measurements are available. Weekly comparisons are also included in exported reports and optional AI summaries.
- **Apps in this analysis period** uses the selected time range and focus to show recorded top apps, peaks, averages while listed, and matches near high system CPU, memory, or CPU-temperature readings. These are time associations, not proof of a cause; process I/O does not identify which app filled storage. Older hardware history has no invented app attribution. App summaries are included in manual report exports and optional AI analysis, whose confirmation explicitly mentions app names.
- Optional AI-assisted analysis using your own provider and API key; no AWS relay is required. AI reports use short **Main finding**, **Change**, **Next step**, and **Coverage** summary lines, followed by up to three evidence-based findings and three prioritised actions. Bold labels and numbered steps render in the page and exported reports; raw provider HTML, links, and images are never embedded. Cached reports receive the formatting too; run analysis again for the shorter wording.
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

App resource sampling shares the monitoring worker and respects consent, pause/resume, and the **App resource monitoring** checkbox. Only process basenames and numeric top-app summaries are persisted: no process paths, command lines, window titles, document titles, or PIDs. Hourly history retains at most 20 app names per resource per hour for up to 30 days (or the shorter configured telemetry retention), using the existing encrypted database. Averages describe times an app appeared among the top five, not its usage throughout unobserved or unlisted time. **Delete all data** removes app history too. Cleanup excludes the running application's extracted bundle so it cannot delete its own update dependencies.

Raw observations are retained for **7 days** by default. Mergeable hourly statistics and event history are retained for **365 days**. Set `SEESYST_RAW_RETENTION_DAYS` and `SEESYST_RETENTION_DAYS` before launch to adjust these periods. Maintenance runs on startup and daily while monitoring. Raw observations, summaries, and the migration watermark are written transactionally.

On first launch after upgrading, existing raw observations are streamed into hourly summaries before raw retention is applied. This migration runs in the background and can take time for a large database. Existing daily-average history remains available for charting, but unknown sample counts and peaks are excluded from detailed statistics. Database-open errors preserve the database and any existing backup instead of automatically replacing them.

Coverage and time-above-threshold values are **estimates based on the nominal three-second sampling interval**. They describe monitored observations, not the computer's behaviour while the app was stopped, paused, or offline. Percentiles use histograms with 1°C or one-percentage-point bins. High utilisation or temperature is a signal to investigate, not proof of thermal throttling or a particular application's behaviour. Confirmed process causation, thermal throttling, and per-drive latency are not currently measured.

AI analysis remains optional. Configure **Settings > AI analysis** with Groq, OpenAI, Google Gemini, or a custom OpenAI-compatible service. Select a chat-capable model your account supports and enter your own API key. **Check key / load models** lists models without sending monitoring data. Save the settings, then use **Run AI Analysis** on the Analysis page.

Requests go directly to the selected provider's `/chat/completions` API after confirmation of the destination, model, and possible API charges. There is no SeeSyst Lambda dependency or 24-hour application cooldown. Provider rate limits and billing still apply. Chat-product subscriptions are separate from API credentials and usage.

Keys can be kept for the current session or remembered in separate Windows DPAPI-encrypted files for each provider/base URL. Keys are never written to plain settings, included in telemetry or reports, or echoed in provider-error messages. Use **Remove key** to remove a provider's saved and session key. Custom hosted services require HTTPS; unencrypted HTTP is allowed only for loopback addresses such as `localhost` (including local services without authentication). Redirects are refused so credentials are not forwarded to another destination.

Provider API formats: [Groq](https://console.groq.com/docs/openai), [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create), and [Gemini compatibility](https://ai.google.dev/gemini-api/docs/openai). Model availability depends on the provider and your account; model IDs are editable rather than tied to SeeSyst releases.

Derived telemetry and findings are sent only when you run AI analysis. Cached results are separated by provider, model, range, metric focus, and display unit; older observations are identified. Local findings and reports continue to work without an API key or internet connection.

## GitHub updates

**Settings > Application updates** checks the public [SeeSyst releases](https://github.com/afarrelly90/SeeSyst/releases) feed. Packaged Windows builds can check daily in the background; this can be disabled. Checks and errors stay inside Settings. **Download update** verifies a download and then offers **Restart now** or **Later**. The prompt waits until the app is visible and active and current analysis/cleanup has finished, so it does not appear over a minimized app. **Restart to apply** remains available if you choose Later.

The separate **Download, install, and restart automatically** toggle is off by default. Enabling it also enables update checks and authorizes the full update flow without a restart prompt. It waits for current analysis or cleanup to finish and returns automatic updates to the background (tray, or minimized if no tray is available). Disabling it cancels an automatic download and prevents a pending automatic install. Source checkouts cannot enable in-place automatic installation.

The updater accepts only newer stable versions with a matching Windows architecture. It verifies the published file size, SHA-256 checksum, and executable architecture before enabling installation. Downloads come from this repository's GitHub Release assets; a GitHub token or AI API key is not needed. These integrity checks trust the configured GitHub repository; they are not an independent publisher signature.

An up-to-date app reports that no newer published stable release is available and shows its installed version. A failed connection means the update status could not be checked, even if you already have the latest version. Connection errors distinguish certificate validation, DNS, timeouts, proxy authentication, GitHub rate limits, and blocked or interrupted connections. The updater honours configured proxy settings and uses Windows-native certificate-chain validation through [truststore](https://truststore.readthedocs.io/en/stable/), including the system's trusted roots and missing intermediate certificates. Certificate and hostname verification remain enabled for checks, checksums, and downloads; there is no unverified fallback. A PC with an invalid clock, untrusted inspection certificate, or blocked network can still fail validation. See [Python's proxy handling](https://docs.python.org/3.12/library/urllib.request.html#urllib.request.getproxies) for how environment and Windows settings are used.

The packaged application already requests administrator access for hardware monitoring. Updates are staged in an administrator-owned `%ProgramData%\SeeSystUpdater` directory, with protected permissions. A hidden Windows PowerShell helper waits for the running application to exit, replaces the executable, keeps a `.SeeSyst-*.previous` backup beside it, and restarts the app. Replacement/start failures are reported inline on the next launch, with rollback attempted when replacement or early startup fails. The updater does not replace monitoring databases, settings, or saved API keys. Confirmed old executable backups can be removed manually when no longer needed.

Source checkouts can check release information but cannot replace the Python interpreter or run the installer. Update source checkouts through Git. The updater does not install on every commit or download temporary Actions artifacts: it follows published Releases only.

### Publishing an update

1. Set `__version__` in `app/version.py` to a new stable `X.Y.Z` version, for example `1.0.6`. Update the README's displayed version to match.
2. Commit and push the reviewed changes to **main**, or merge a pull request containing the version bump into **main**.
3. The `Publish Windows release` workflow reads `__version__`, runs tests, builds `SeeSyst-windows-x64.exe`, and generates its `.sha256` file. It automatically creates the matching `vX.Y.Z` tag at the tested commit and publishes the Release after both assets have uploaded.

No manual tag or Release creation is required. Only the value in `app/version.py` controls the release version; changing the README's version label alone does not publish an update. Changes to the release workflow or its helper also check for an unpublished application version, so installing this automation can publish the current version once. Already published versions are skipped, published assets are never overwritten, and older versions cannot become the latest stable release. Existing tags belonging to another commit require a new version number.

For a failed or interrupted release, use **Actions > Publish Windows release > Run workflow** on **main**. A draft for the same commit can resume uploading; if the code changed after its version tag was created, bump the version before retrying. Manually pushed matching version tags are still supported.

GitHub Actions must be enabled and the release job must be allowed to write repository contents. No AWS service or additional release token is required; the workflow uses the repository's built-in `GITHUB_TOKEN`. If no stable Release has been published yet, the app reports that no newer published stable release is available. The first updater-enabled build needs to be distributed once; subsequent version bumps can be installed from within the app.

### Testing an update

After both stable Releases and their Windows assets have been published:

1. Download `SeeSyst-windows-x64.exe` from an older published Release that includes the updater, for example **v1.0.4**, and run it.
2. Open **Settings > Application updates** and confirm the installed version matches that older Release.
3. Select **Check now**. The app should offer the newer published stable version, for example **1.0.5** once that Release is published. A README edit or source commit by itself does not trigger an update.
4. Select **Download update**, wait for verification, then choose **Restart now** in the prompt (or **Restart to apply** later). Older clients use **Install & restart** instead.
5. After restarting, confirm the installed version matches the version offered. Checking again should report no newer stable release, provided another Release has not been published meanwhile.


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
