# iOS 27.2 (24B119) software-UI via dylib injection — Fase 0 design

Date: 2026-12-06. Device: Galaxy S10+ (SM-G975F/DS, Exynos 9820, `beyond2lte`).
Target userland: stock iOS 27.2 24B119, iPhone12,1/N104 (same dyld_shared_cache
HakiOS targets, so its 24B119 addresses apply to us).
Reference (authoritative, treated as the "docs"): HakiOS
`oosexgang/hakios-xnu-kernel` @ `e72c3edd61e1fde30a1588fabdfb6c00b97b861e`.
Status when written: **design only.**

**Fase 0a status:** the [native build at `6bf432f`](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/47703735505)
succeeded. Local HFS image preparation was blocked by the unresponsive
`Codex-S10-Build` WSL environment. There is no verified Fase 0a BOOT/USERDATA
pair or handset result. Its success criterion is a diagnostic message from
the expected process in that boot; a visible Setup screen is a separate result.
The [standalone display test](2026-12-06-ios27-brightness-scale.md#full-screen-pixel-replay-on-the-pc)
checks the port's pixel copy locally. The [passive diagnostic follow-up](2026-12-07-ios27-native-boot-ui.md)
identifies BackBoard's own Apple-logo presentation and SpringBoard connection
in both prior boots. The “transition deferred” message came from the
accessibility Home click controller. The original in-process test has not run.

The [current handset experiment](2026-12-07-ios27-blending-and-backlight.md)
uses the framebuffer driver and native `backboardd` EDR owner. The 0a
design below is historical; its image is not the selected flash target.

The [two matched boots](2026-12-06-ios27-dvfs-runtime.md) both delivered a
main-display layout. The symptom counts below came from a multi-boot decode;
the proposed causes and HakiOS comparisons are hypotheses for this Galaxy.

## 1. Why the current port might show no UI (pre-flash hypotheses)

The original design proposed three explanations based on the external port
and a multi-boot decode. The matched S10+ traces do not establish any of
them as the cause of the missing Setup screen.

1. **CoreAnimation bails to Metal instead of software.** iOS 27 CA, seeing our
   bare `sgx` accelerator stand-in but no usable Metal, logs `setGPURole … nil
   IOGPU` / `Metal _device bail` and never composites. HakiOS forces the
   software fallback by **emptying Metal's static device array in-process** so
   `MTLCreateSystemDefaultDevice()` returns nil and CA takes its own software
   rasterizer (ref: `userland/userland/src/inject.c`, the `my_renderer` /
   `CAMetalContextCreate` discussion; the Metal device array block at cache
   `0x181a3442c`).
2. **No libEDR server → CA stalls holding the display-thread lock.** With no
   CoreBrightness, nothing serves `com.apple.libEDR.Notification`; CA asks
   libEDR for a client with timeout 0 every frame (~44/s) → our 9,268 "EDR
   retry" events. HakiOS starts the server **inside backboardd**
   (`edr_server_start`: `dlopen libEDR`; `EDRServerStartService()`;
   `EDRServerAddMainDisplay(1)`).
3. **SpringBoard stalls on activation/setup + FrontBoard launch watchdog.**
   HakiOS injects activation=activated / setup-reason=none (`inject_sb.c`,
   24B119 method addresses in `inj26.sh`) and sets prefs (purplebuddy
   `SetupDone`, FrontBoard watchdog off). Our `B2LWatchdog.cpp` is only the
   *hardware* watchdog, not FrontBoard's launch watchdog.

## 2. The mechanism we must add: `kern.exec_inject`

HakiOS injects by having the kernel add `DYLD_INSERT_LIBRARIES=…` to a matching
program's environment at exec (dyld then loads the unsigned dylib because the
AMFI stand-in / code-sign bypass allows it). Source:
`kernel/patches/0006-bsd-process.patch`, patching `bsd/kern/kern_exec.c`:

- `static char exec_inject_conf[4096];`
  `SYSCTL_STRING(_kern, OID_AUTO, exec_inject, CTLFLAG_RW|CTLFLAG_LOCKED, …)`
  — config string `"LIBRARY NAME NAME … [; LIBRARY NAME …]"`.
- `exec_inject_env(imgp, env, size)` — matches `imgp->ip_ndp->ni_cnd.cn_nameptr`
  against each group; builds `DYLD_INSERT_LIBRARIES=lib1:lib2`.
- In `exec_extract_strings()`: after the normal env copy, if `exec_inject_env`
  returns true, `exec_add_user_string(imgp, …, inject_env)`, then
  `imgp->ip_argspace -= new_ptr_size; imgp->ip_envc++;`.

**Config delivery (our adaptation).** HakiOS's custom init sets the sysctl before
handing to launchd. We have no such init; a userland job would race backboardd.
So for the spike the b2l `exec_inject_conf` is **initialised to a baked-in
constant** (the dylib path + target process), guaranteed set before any exec.
The RW sysctl remains for override/debug. Later we can have the kernel read a
file from the mounted root at `bsd_init`, or a launch-cache job, once ordering
is handled.

**SHA-pin note.** `bsd/kern/kern_exec.c` is already transformed by the
`software_edr` variant (input `321d817d…` → prepared `2a00a444…`). The
`exec_inject` transform must layer on the software_edr-prepared file; reproduce
that prepared file locally (raw + the software_edr edits) to pin the new
prepared SHA, exactly as `transform_dvfs` pins B2LCPU.cpp.

## 3. The payload: `libb2l-inject.dylib` (backboardd)

Faithful subset of HakiOS `inject.c`, gated to backboardd via `getprogname()`:

- **Minimum to composite in software**, in this order (HakiOS `hakios_init` →
  backboardd branch): empty Metal's device array (force software) → optionally
  swizzle `-[CAWindowServer _detectDisplays]` → `edr_server_start()`.
- Uses 24B119 dyld_shared_cache addresses with `slide =
  _dyld_get_shared_cache_range() - CACHE_BASE`. Needed addresses already in
  HakiOS inject.c for 24B119: Metal device-array block `0x181a3442c`,
  `VT_APPLE_CLCD_DISPLAY 0x1d5b44520`, `VT_EAGL_SERVER 0x1d5b45c58`, plus the
  EAGLServer/renderer addresses. These match our device (same 24B119 arm64e
  cache).
- `edr_server_start` is self-contained (two `dlsym`s from Apple's libEDR). No
  Mesa/GLES dependency for the pure `gpu=0` software path (CA has its own
  software rasterizer; the Mesa `eagl.c` path is a separate, better route we do
  NOT need for first UI).

Licensing/AGENTS: the dylib is **original code** calling Apple APIs (reusing
HakiOS's MIT-lineage logic/addresses), not a redistributed Apple binary. The
stock iOS root stays private, never in Git/releases.

## 4. Staged plan (de-risked)

- **Fase 0a — prove the mechanism (lowest risk).** Add `exec_inject` to the b2l
  kernel; build a *trivial* `libb2l-inject.dylib` whose constructor only logs
  `B2L inject: constructor ran in <proc>`; bake config `"<path>
  backboardd"`; place the dylib in the flashed root image. Flash, confirm the
  log line appears from backboardd. This validates the NEW risky infrastructure
  (kernel exec hook + code-sign bypass on an inserted dylib + image placement +
  config delivery) without the intricate window-server payload.
- **Fase 0b — real backboardd payload.** Add Metal-device removal + EDR server
  (+ `_detectDisplays` if needed). Flash, check: EDR retries gone, `main-display`
  stops publishing nil, CA composites. Decisive test of the whole approach.
- **Fase 1 (later).** `libb2l-inject-sb.dylib` into SpringBoard (activation /
  setup, 24B119 addresses) + prefs (purplebuddy, FrontBoard watchdog off).
- **Fase 2 (later).** Static poster/wallpaper (`inject_poster.c`), status bar.

## 5. Integration points in this repo

- Kernel: new `transform_exec_inject` on `bsd/kern/kern_exec.c` in
  `scripts/ios27-root-build.py`, layered on the software_edr-prepared file, as a
  new build variant (e.g. `--ios27-ui-inject`) above `CompositorDvfsExperiment`,
  with input/prepared SHA pins + a linked-marker check and a host test.
- Payload: `libb2l-inject.dylib` source under the repo (original code); built on
  the CI macOS runner (Xcode 27) for arm64e using the known chained-fixups +
  ldid trick (`darwin26-boot.md` item 4: build arm64 with `-Wl,-fixup_chains`,
  set header CPU subtype to arm64e `0x80000002`, then `ldid -S`).
- Image: place the dylib (and later prefs) into the custom root the port's
  HFS/APFS root-writer pipeline builds; ensure the baked `exec_inject_conf` path
  matches where it lands.
- Delivery/workflow: thread the new flag through `ios27-root-delivery.py` and
  the CI workflow, as done for `--ios27-compositor-dvfs`.

## 5a. This matches the port's own design (docs/0101)

The port already designed exactly this mechanism and built the userspace side,
then gated activation. `docs/0101-runtime-compat-review.md` (port @ 9c6bae4):

- "Publish two owned, versioned libraries under `/usr/local/libexec`, using the
  existing root-owned, no-follow, sync-before-publication mechanism. Load them
  through an exact-path `DYLD_INSERT_LIBRARIES` addition." — the same mechanism
  as our `b2l_exec_inject`, targeting the same processes (backboardd,
  SpringBoard, Preferences, iconservicesagent, installd).
- The port ships the compat dylib sources (`userspace/graphics-compat.m`,
  `userspace/hfs-install-compat.m`, `userspace/b2l-runtime-mode.h`) built for
  the iOS arm64e ABI, plus a publisher for owned libraries. But the kernel-side
  `DYLD_INSERT_LIBRARIES` addition itself is only *proposed* there, not present
  in the pinned source — which is exactly the gap `b2l_exec_inject` fills.

**Consequences for Fase 0a (corrections to §3/§5):**
- Publish the payload at **`/usr/local/libexec/libb2l-inject.dylib`** (the
  port's convention), via the port's existing owned-library publisher, instead
  of placing it ad hoc at `/usr/lib`. The baked kernel path is updated to match.
- Prefer **reusing the port's arm64e userspace build + publisher** (the same that
  builds/publishes `graphics-compat.m`) over a parallel toolchain, so the
  payload is built and placed the way the port already proves.
- **Approval gate (important).** 0101 records that "automatic approval review
  rejected privileged process injection"; activation "requires explicit approval
  of this mechanism, not just the desired outcome", because it is "persistent
  code running inside privileged services and UI processes." On this device the
  owner has explicitly directed Fase 0a, which is that approval; it is recorded
  here for provenance. Rollback remains the verified BOOT backup: without the
  boot-arg `b2l_inject=1` and the published library, nothing is inserted.

## 6. Honest assessment

Feasible and well-grounded: we replicate a recipe proven on the exact 24B119
build, reusing HakiOS sources + addresses. But it is multi-step, multi-week
work touching the kernel exec path, an arm64e dylib toolchain on CI, and the
root-image pipeline. Fase 0a is the cheap decisive first proof; everything else
is gated on it. Probability of first UI is materially higher than the earlier
blind compositor tweak, but not certain — HakiOS needed many iterations.
