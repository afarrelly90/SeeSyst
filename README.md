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
- Analysis ranges: 7 days, 30 days, 6 months, and 1 year.
- Trend charting across usage and thermal metrics.
- Rule-based bottleneck detection (thermal pressure, high RAM usage, disk growth trends).
- Optional AI-assisted analysis from a remote endpoint for key protection (AWS Lambda).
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

## Tech Stack
- Python
- PySide6 (Qt desktop UI)
- LibreHardwareMonitor (via pythonnet and CLR bridge)
- AWS Lambda (AI analysis endpoint)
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
