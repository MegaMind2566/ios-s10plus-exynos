# iOS 27.2 (24B119) compositor + Exynos 9820 DVFS attempt — design and decision

Date: 2026-12-06. Device: Galaxy S10+ (SM-G975F/DS, Exynos 9820, `beyond2lte`).
Status: **built/wired; not yet flashed or runtime-verified.** This record
documents the design, the evidence that reframed it, and the decision to flash
anyway for empirical confirmation.

**Post-flash correction:** the 245,617-row decode below spans three boots.
The [per-boot runtime comparison](2026-12-06-ios27-dvfs-runtime.md) replaces
the aggregate interpretation: the immediate control and DVFS boot both
delivered a main-display layout. The cause of the missing Setup UI is open.

## 1. What the previous boot showed (Attempt 1, software-render stand-in)

The `feat/ios27-software-render` kernel (bare `IOAcceleratorES` named `sgx`
published in `AppleCLCD::start`, no Metal/GLES advertised) booted to the Apple
logo and progress bar but **produced no UI** after ~50 minutes. Native decode of
that boot's lockdown traces (`myboot-decode-01`, 245,617 rows) found, repeatedly:

- `FBSDisplayLayoutService … publishing nil` for `com.apple.frontboard.main-display`;
- `setGPURole … nil IOGPU device ref` and Metal `_device` bail in backboardd;
- MobileGestalt `opengl-standard property of sgx is invalid ((null))`;
- `com.apple.libEDR.Notification` lookup failing (error 3) **and** backboardd
  retrying its EDR client context without end (9,268 events);
- no SpringBoard scene, `Buddy pid` = 0 across all samples.

## 2. The finding that reframed the "GUI fix"

HakiOS's own record (`oosexgang/hakios-xnu-kernel`,
`Documentation/darwin26-boot.md`, `metal-plugin.md`, `metal-glass.md`) is the
authoritative reference for 24B119 software-rendered UI. It shows that reaching
the home screen with `gpu=0` (no Metal, pure CoreAnimation software renderer —
exactly our path, since there is no Mali driver) is **not a kernel change**. In
HakiOS's words, "what it took, in order" included:

1. iPhone12,1 / N104 identity — SpringBoard drew its first frame only with it
   (we already use N104, correct for 24B119);
2. a **userland injection framework** (`libhakios26.dylib` into backboardd,
   SpringBoard, PosterBoard) for framebuffer swaps, backlight, activation,
   display-completion and wallpaper/poster injection;
3. **watchdog disable** via `FBDisableWatchdog` / `BKNoWatchdogs` /
   `FBLaunchWatchdog*Scale*` prefs — without it every app is killed at launch
   ("Provision violated for watchdog process-launch");
4. a **daemon-level EDR name drop** (`com.apple.libEDR.Notification`): 2 frames
   in 290 s before, 3100 after;
5. `kern.exec_inject` raised 512 → 4096 (patch 0022);
6. patience: lock screen ~12 minutes after kernel start **under QEMU**.

Our boot's markers (§1) match HakiOS's pre-fix state exactly. The blocker is the
**userland framework we do not have**, not a missing accelerator property. The
kernel-side stand-in already matches HakiOS's kernel side. There is therefore no
well-founded kernel-only GUI change to make; building the userland framework is
a separate, much larger effort (weeks), explicitly out of scope here.

## 3. Decision

The owner, informed of §2, chose to **flash the combined GUI-stand-in + DVFS
build anyway** for empirical confirmation (UI almost certainly unchanged) and to
land the DVFS driver, which is a real, independent gain. UI is not expected.

## 4. The DVFS driver (`--ios27-compositor-dvfs`)

Exynos 9820 ACPM DVFS clock-pin, layered on the software-render accelerator
stand-in. Injected into `iokit/Kernel/arm/B2LCPU.cpp` by `transform_dvfs` in
`scripts/ios27-root-build.py`:

- input `B2LCPU.cpp` sha256 `46a7944b4192afdbff93075b433d591fdfc4eed73ae04c8a801c37353383a3dc`
  (raw port source at pin `9c6bae4`; no earlier transform touches it);
- prepared sha256 `79df7b20568f9803f111385fe3879653dacf6299342a55faa58ff7f4204bf1a9`;
- linked marker `B2L DVFS: Exynos 9820 clusters pinned to top OPP`.

Protocol adapted from y2sios `redwood_exynos_acpm.c` (Samsung `acpm_ipc.c` /
`cal-if/acpm_dvfs.c`). Addresses/ids identical between Exynos 990 and 9820:
ACPM interrupt block `0x15900000`, APM SRAM `0x02039000` (`0x38000`), framework
initdata at SRAM+`0x7000`, DVFS on channel 5; domains CL0 = 2 (A55, cpus 0–3),
CL1 = 3 (A75, 4–5), CL2 = 4 (M4, 6–7). Top OPPs from `exynos9820.dts` cpufreq
domains: **CL0 1,950,000 / CL1 2,400,000 / CL2 2,080,000 kHz** (S-Boot leaves
the big cores near 1 GHz, and HakiOS confirms "without cpufreq all cores run at
300 MHz").

`b2l_dvfs_pin_max()` runs once on CPU0 at the end of SMP bring-up (after
`B2LCPU::finishStartup` verifies 8/8 CPUs, timer and bidirectional SGI1, before
the coordinator thread exits): it `ml_io_map`s the two blocks, parses the
channel descriptor, and sends one `FREQ_REQ` per cluster. Every loop is bounded
(channel count ≤ 32, 20 ms IPC wait via `IODelay`) and every SRAM offset is
range-checked, so a descriptor-layout mismatch logs and returns without changing
a clock — it cannot hang the boot. No PLL register is touched; ACPM owns the
PLLs and sets voltage first.

## 5. What is verified vs pending

- Verified (host): transform anchors unique; prepared sha256 reproduced;
  marker present; 454/454 regression tests pass; both delivery/build scripts
  import and `py_compile` cleanly.
- Pending (requires a measured boot): that the 9820 ACPM accepts the request on
  this handset (990/9820 descriptor-stride assumption), the resulting boot-time
  speed-up, and — expected negative — that the UI is still absent without the
  userland framework. To be captured read-only and decoded natively, then
  compared against `myboot-decode-01`.
