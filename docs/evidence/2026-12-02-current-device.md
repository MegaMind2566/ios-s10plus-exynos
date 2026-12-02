# Current host USB observation - 2026-12-02

A new bounded, read-only Windows present-device query found **zero interfaces
matching the previously observed Samsung Download-mode USB VID/PID**.
The result was confirmed using a direct case-insensitive prefix comparison,
avoiding ambiguity in the first query's regex escaping.

This does not establish that no handset is connected in another mode. It does
not verify model, firmware, bootloader unlock, partition geometry, BOOT capacity,
recoverability or any historical runtime state. The earlier observation of two
Download-mode interfaces remains a separate historical result.

Only allowlisted class/status values and a count were eligible for output.
No device instance ID, serial, IMEI or raw device listing was published. No ADB
command, mode change, driver installation, partition read/write, flash, wipe or
EFS/radio operation occurred.

Live target/layout and a concrete recovery route remain prerequisites to any
future flash candidate. A successful local firmware build is not permission or
evidence that the handset can safely accept it.

## Continuation observation: 08:47:28 UTC

A further bounded present-device query on 2026-12-02 again returned **zero**
interfaces matching the previous Download-mode prefix. Output was restricted
to UTC time, scope/count and false write/model/layout-verification booleans.
No device identifier, raw listing, ADB command, driver change, mode change or
handset write was performed. Live target/layout/recovery remain unverified.

## Reconnection: 12:45:53 UTC

The bounded query at **12:42:54 UTC** still found zero matching interfaces. The
owner then confirmed reconnecting in Download/Odin. The new query at
**12:45:53 UTC** found **two** matching Samsung interfaces, classes **USB** and
**Modem**, both status **OK**. They are two interfaces, not evidence of two phones.

A separate bounded driver-service query at **12:46:53 UTC** returned
`dg_ssudbus` and `Modem`; these are generic driver names, not device identifiers.
No WinUSB/libusb binding of this handset was established. A host-tool check
found neither `heimdall` nor `usbipd` on PATH. The presence of Windows' generic
WinUSB driver elsewhere does not mean this handset uses it.

The owner reaffirmed bootloader/OEM unlock but could not provide the other
Download-screen fields. This remains owner-reported: PRODUCT NAME, RP SWREV,
firmware identity, live PIT/GPT/BOOT capacity and a concrete compatible stock
recovery package are still unverified. The USB VID/PID is not a model identifier.

Only present-device/service metadata was read. No modem command, Odin handshake,
PIT read, driver replacement, USB rebinding, mode change or handset write ran.
No instance IDs, serials, IMEI, DID or raw device listing were published.

## Flash-goal continuation: 20:34:06 UTC

After the owner explicitly requested continuing through the handset flash,
a bounded host present-device query found **two Samsung 04E8:685D interfaces**:
USB / `dg_ssudbus` and Modem / `Modem`, both **OK**. No `heimdall`, `adb` or
`usbipd` executable was found on the inspected PATH; this does not establish
their absence from all host locations.

This confirms current interface presence, not SM-G975F identity, bootloader
unlock/SWREV, firmware or live partition geometry. No port was opened, modem/
Odin command sent, driver changed, mode changed or handset written. Unique
instance IDs and personal/device identifiers were not printed or published.
Private record: `out/experiments/flash-target-readiness-02/host-usb-observation.json`.

## Owner-enabled ADB technical reads: 20:45-20:50 UTC

The owner switched to ADB and explicitly authorized technical inspection. The
existing platform-tools **37.0.1** adb.exe and its two ADB DLLs had valid Google
Authenticode signatures. The first query found one **unauthorized** transport;
after the owner pressed Android's consent button, one authorized transport was
used explicitly. Its unique identifier was never printed or retained.

Actual selected properties report **SM-G975F / beyond2 / Exynos 9820**, Android
**12**, bootloader/build **G975FXXUHHXJ1**, matching the preserved stock set.
`ro.boot.flash.locked=0`, `ro.boot.vbmeta.device_state=unlocked`,
`ro.boot.verifiedbootstate=orange`, and `sys.oem_unlock_allowed=1`.
FRP/KG/reactivation-lock properties were unavailable: their states are not
inferred from absence. Shell UID is **2000**, not root.

Live physical aliases are lower-case: `boot` resolves to **sda14**, recovery to
**sda15**, system to **sda25**, vendor to **sda26**, userdata to **sda31**.
The initial uppercase-only selection found no matches; the corrected unique
case-insensitive label selection preserved the exact observed alias. Sysfs and
the read-only BOOT-size ioctl were denied to shell, without root escalation.
Kernel `/proc/partitions` metadata was readable:

| Selected partition | Kernel-reported capacity, bytes |
| --- | ---: |
| BOOT | 57,671,680 |
| RECOVERY | 67,633,152 |
| SYSTEM | 5,976,883,200 |
| VENDOR | 1,153,433,600 |
| USERDATA | 119,126,622,208 |

BOOT/recovery capacities corroborate the independently decoded stock lengths.
These are live kernel-reported KiB capacities, not a raw PIT/GPT/start-offset
readback or a tested restoration transport. No partition contents, personal
files, IMEI, serial, SIM or network data were read/exported. No driver, mount,
mode or partition was changed by these reads. The phone remains on stock Android.
Private records: `out/experiments/flash-target-readiness-03/`.
