# SeeSyst

Current version: **1.0.8**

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
- **Bottlenecks & upgrades** opens a dedicated page from Analysis, sharing its selected historical period. It separates measured resource pressure, telemetry-backed upgrade advice, optional upgrade exploration, hardware/goals, and prices. See the details below.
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

AI analysis remains optional. Configure **Settings > AI analysis** with Groq, OpenAI, Google Gemini, or a custom OpenAI-compatible service. Select a chat-capable model your account supports and enter your own API key. **Check key / load models** lists models without sending monitoring data. Save the settings, then use **Run AI Analysis** on the Analysis page. Fresh Groq configurations default to `openai/gpt-oss-120b`; saved model choices are preserved.

Requests go directly to the selected provider's `/chat/completions` API after confirmation of the destination, model, and possible API charges. There is no SeeSyst Lambda dependency or 24-hour application cooldown. Provider rate limits and billing still apply. Chat-product subscriptions are separate from API credentials and usage.

Keys can be kept for the current session or remembered in separate Windows DPAPI-encrypted files for each provider/base URL. Keys are never written to plain settings, included in telemetry or reports, or echoed in provider-error messages. Use **Remove key** to remove a provider's saved and session key. Custom hosted services require HTTPS; unencrypted HTTP is allowed only for loopback addresses such as `localhost` (including local services without authentication). Redirects are refused so credentials are not forwarded to another destination.

Provider API formats: [Groq](https://console.groq.com/docs/openai), [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create), and [Gemini compatibility](https://ai.google.dev/gemini-api/docs/openai). Model availability depends on the provider and your account; model IDs are editable rather than tied to SeeSyst releases.

Derived telemetry and findings are sent only when you run AI analysis. Cached results are separated by provider, model, range, metric focus, and display unit; older observations are identified. Local findings and reports continue to work without an API key or internet connection.

## Bottlenecks and upgrade advice

Open **Bottlenecks** in the sidebar directly below **Analysis**, or choose **Bottlenecks & upgrades** within Analysis. Both entries use the same performance-chip icon. The dedicated page reuses Analysis's asynchronously loaded history; it does not rescan hardware or reload the page on every monitoring tick. The history period stays shared with Analysis. Each tab uses one page scroll: resource tiles, a goals-first system form, a main AI takeaway with numbered option cards, short compatibility badges, and individual price cards. Technical evidence, additional hardware fields, complete AI replies, and eBay API setup live in expandable sections. Repeated reading updates reuse the cards and preserve the selected tab and open details. Advice remains a labelled snapshot when readings change, and results for a different provider, hardware profile, target, or selected period are discarded if those inputs change during a request.

- **Overview** shows CPU, GPU, RAM, VRAM, storage capacity and disk-activity signals, with observation coverage and practical checks. Repeated high temperatures call for cooling/power investigation first. New mergeable hourly counters preserve concurrent CPU-high/GPU-lower, GPU-high/CPU-lower and both-high observations. Older rollups without these counters remain explicitly unknown; no concurrent pattern is invented from independent averages. Existing history is not tagged to a hardware configuration and can predate an upgrade.
- **Your system** detects CPU, GPUs, motherboard model, system model, reported memory modules/slots and drive models through read-only Windows queries in a worker. It collects no serials, unique product identifiers, user names or computer names. Detection runs when this page is first opened after monitoring consent, or when **Detect hardware** is selected; manual corrections survive subsequent detection. Device type, CPU socket, PSU details and clearance can be confirmed manually. Detection is not a compatibility certificate. Gaming is the default workload; country defaults to **Ireland**, currency to **EUR**, and budget/resolution/FPS targets are user-selected. Only goal preferences are remembered; hardware details, workload notes, price tokens and upgrade advice stay in memory for the session.
- **Upgrade advice** asks the configured AI provider whether the observed pressure and symptoms justify an upgrade. Keeping the current system is a valid result. Mark whether the history includes the workload you want to improve. **Compare a part** instead compares a requested GPU/CPU/RAM/storage change or suggests a shortlist for a specified goal. Gaming exploration requires resolution and native FPS/refresh targets. Neither mode runs automatically: review the snapshot-sharing checkbox, then choose its request button. The request includes hardware models, selected telemetry, bounded top-app summaries and goals. Optional user-checked price references can also be included. Provider charges and limits apply.
- **Compatibility** includes deterministic checks for reviewed desktop candidates: a declared CPU socket mismatch requires a motherboard change, and a DDR-generation mismatch requires appropriate replacement memory. Matching sockets still need the exact board/revision/CPU-support list and BIOS. GPU checks flag a user-entered PSU rating below the manufacturer's reference requirement, while still requiring exact PSU/card/connector/clearance verification. Laptop desktop-CPU/GPU replacements are not treated as normal upgrade paths; RAM/SSD replaceability also requires the exact model's service manual.
- **Find prices** provides country-specific shopping/eBay search links without an API account. Optional live listing searches use the public [eBay Browse API](https://developer.ebay.com/api-docs/buy/browse/resources/item_summary/methods/search) with the user's own application access token and [production access](https://developer.ebay.com/api-docs/buy/buy-requirements.html). The token is session-only and never sent to the AI. Only a part query and marketplace/delivery country go to eBay. Results are dated, show original currencies and known shipping, and clear when the query/country changes. These are item-price-sorted marketplace matches, not a whole-market best-price guarantee; exact model/condition, checkout stock, VAT/import fees, shipping and delivery restrictions still need checking. No currency conversion or complete bundle price is invented. A selected listing enters AI advice only after the user checks its exact model/condition and enables its use as a price reference.

The manufacturer reference set is a small, **dated desktop candidate list**, not a live benchmark/availability feed or an exhaustive ranking. It is reviewed in `app/services/upgrade_catalog.py` and flags reviews older than 90 days. Sources are linked in the page: [NVIDIA GPU specifications](https://www.nvidia.com/en-us/geforce/graphics-cards/compare/), [AMD GPU specifications](https://www.amd.com/en/products/specifications/graphics.html), [AMD Ryzen platforms](https://www.amd.com/en/partner/articles/ryzen-9000-series-processors.html), and [Intel platform specifications](https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/006/package-support/). AI model knowledge alone is not represented as a current market check. Price API access is optional and requires a separate eBay account/token; the app ships no retailer credentials or purchase automation.

CPU-versus-GPU balance depends on the game/app, settings, resolution and performance target. Aggregate load, temperature or component names cannot establish a universal bottleneck percentage, guaranteed FPS uplift or a bottleneck-free pairing. Frame times are not measured. Since 1.0.8 SeeSyst records the busiest CPU core, CPU/GPU power, NVIDIA power and thermal clock limits, and which game was in the foreground, so game-only load patterns can be compared. High utilisation can be expected under load; compare representative workloads and exact part requirements before buying. [Intel's bottleneck guidance](https://www.intel.com/content/www/us/en/gaming/resources/what-is-bottlenecking-my-pc.html) explains why workload context matters.

**Delete all data** clears the page's hardware details, advice, pending results and price token alongside monitoring history. Clearing cached AI reports also invalidates upgrade advice. Background jobs open no dialogs or browser windows; retailer/source/offer links open only on a user click. Automatic application updates wait for active upgrade/inventory/price requests to finish before restarting.

## GitHub updates

**Settings > Application updates** checks the public [SeeSyst releases](https://github.com/afarrelly90/SeeSyst/releases) feed. Packaged Windows builds can check daily in the background; this can be disabled. Checks and errors stay inside Settings. **Download update** verifies a download and then offers **Restart now** or **Later**. The prompt waits until the app is visible and active and current analysis/cleanup has finished, so it does not appear over a minimized app. **Restart to apply** remains available if you choose Later.

The separate **Download, install, and restart automatically** toggle is off by default. Enabling it also enables update checks and authorizes the full update flow without a restart prompt. It waits for current analysis or cleanup to finish and returns automatic updates to the background (tray, or minimized if no tray is available). Disabling it cancels an automatic download and prevents a pending automatic install. Source checkouts cannot enable in-place automatic installation.

The updater accepts only newer stable versions with a matching Windows architecture. It verifies the published file size, SHA-256 checksum, and executable architecture before enabling installation. Downloads come from this repository's GitHub Release assets; a GitHub token or AI API key is not needed. These integrity checks trust the configured GitHub repository; they are not an independent publisher signature.

An up-to-date app reports that no newer published stable release is available and shows its installed version. A failed connection means the update status could not be checked, even if you already have the latest version. Connection errors distinguish certificate validation, DNS, timeouts, proxy authentication, GitHub rate limits, and blocked or interrupted connections. The updater honours configured proxy settings and uses Windows-native certificate-chain validation through [truststore](https://truststore.readthedocs.io/en/stable/), including the system's trusted roots and missing intermediate certificates. Certificate and hostname verification remain enabled for checks, checksums, and downloads; there is no unverified fallback. A PC with an invalid clock, untrusted inspection certificate, or blocked network can still fail validation. See [Python's proxy handling](https://docs.python.org/3.12/library/urllib.request.html#urllib.request.getproxies) for how environment and Windows settings are used.

The packaged application already requests administrator access for hardware monitoring. Updates are staged in an administrator-owned `%ProgramData%\SeeSystUpdater` directory, with protected permissions. A hidden Windows PowerShell helper waits for the running application to exit, replaces the executable, keeps a `.SeeSyst-*.previous` backup beside it, and restarts the app. Replacement/start failures are reported inline on the next launch, with rollback attempted when replacement or early startup fails. The updater does not replace monitoring databases, settings, or saved API keys. Confirmed old executable backups can be removed manually when no longer needed.

Source checkouts can check release information but cannot replace the Python interpreter or run the installer. Update source checkouts through Git. The updater does not install on every commit or download temporary Actions artifacts: it follows published Releases only.

### Publishing an update

1. Set `__version__` in `app/version.py` to a new stable `X.Y.Z` version, for example `1.0.8`. Update the README's displayed version to match.
2. Commit and push the reviewed changes to **main**, or merge a pull request containing the version bump into **main**.
3. The `Publish Windows release` workflow reads `__version__`, runs tests, builds `SeeSyst-windows-x64.exe`, and generates its `.sha256` file. It automatically creates the matching `vX.Y.Z` tag at the tested commit and publishes the Release after both assets have uploaded.

No manual tag or Release creation is required. Only the value in `app/version.py` controls the release version; changing the README's version label alone does not publish an update. Changes to the release workflow or its helper also check for an unpublished application version, so installing this automation can publish the current version once. Already published versions are skipped, published assets are never overwritten, and older versions cannot become the latest stable release. Existing tags belonging to another commit require a new version number.

For a failed or interrupted release, use **Actions > Publish Windows release > Run workflow** on **main**. A draft for the same commit can resume uploading; if the code changed after its version tag was created, bump the version before retrying. Manually pushed matching version tags are still supported.

GitHub Actions must be enabled and the release job must be allowed to write repository contents. No AWS service or additional release token is required; the workflow uses the repository's built-in `GITHUB_TOKEN`. If no stable Release has been published yet, the app reports that no newer published stable release is available. The first updater-enabled build needs to be distributed once; subsequent version bumps can be installed from within the app.

### Testing an update

After both stable Releases and their Windows assets have been published:

1. Download `SeeSyst-windows-x64.exe` from an older published Release that includes the updater, for example **v1.0.6**, and run it.
2. Open **Settings > Application updates** and confirm the installed version matches that older Release.
3. Select **Check now**. The app should offer the newer published stable version, for example **1.0.7** once that Release is published. A README edit or source commit by itself does not trigger an update.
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
- LibreHardwareMonitorLib 0.9.6 and its dependencies are bundled in `app/lib` (see `app/lib/README.md`). Install runtime packages with `pip install -r requirements.txt`, or `requirements-dev.txt` for tests and builds.

## Hardware sensors and PawnIO
Since 1.0.8 SeeSyst no longer ships the WinRing0 driver that Microsoft Defender flags (`VulnerableDriver:WinNT/Winring0`). The bundled LibreHardwareMonitor uses [PawnIO](https://pawnio.eu/), a signed driver you install once (`winget install namazso.PawnIO`), for CPU temperature, CPU clocks and power, and motherboard fan readings. Without PawnIO, CPU/memory/disk load and GPU readings still work. On first start, SeeSyst removes WinRing0 leftovers that older SeeSyst versions left behind (only its own service entry and extracted driver copies in `%TEMP%`).

## Credits
- LibreHardwareMonitor: https://github.com/LibreHardwareMonitor/LibreHardwareMonitor
