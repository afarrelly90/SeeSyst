# Bundled driver installer

`PawnIO_setup.exe` is the official, unmodified PawnIO 2.2.0 installer from
https://github.com/namazso/PawnIO.Setup/releases (signed by namazso; "This installer can be
redistributed unmodified"). PawnIO is GPL-2.0 with an exception for programs that talk to it only
through its device IO control interface (https://github.com/namazso/PawnIO), which is how
LibreHardwareMonitor uses it.

SHA-256: `1f519a22e47187f70a1379a48ca604981c4fcf694f4e65b734aaa74a9fba3032`

SeeSyst verifies this hash, then runs `PawnIO_setup.exe -install -silent` only after the user
agrees (see `app/services/sensor_access.py` and `app/pawnio_setup.py`). PawnIO lets
LibreHardwareMonitor read CPU temperature, clocks, power and motherboard fans without WinRing0.
To update: replace the file, update the hash here and `PAWNIO_SETUP_SHA256`.
