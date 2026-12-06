# Decision: the reachable goal is iOS UI via a graphics compositor, not the iOS 27.2 build measured here

Date: 2026-12-06. This records a strategy decision after the iOS 27.2 / 24B119
runtime investigation was completed, and after a source review of the related
Exynos iOS ports. It supersedes the working assumption that the native first
screen («Ciao») could be reached by iterating on this project's iOS 27.2 pair.

## What the iOS 27.2 investigation established

The saved product-ID capture (boot `ec1f2313…`) was read in full. SpringBoard
bootstrapped and `backboardd` chose to present Setup (`SetupDone: NO,
ForceNoBuddy: NO`, CommCenter `kInBuddy`), but `Buddy pid` stayed **0** for the
whole ~68-minute trace: `Setup.app`/PurpleBuddy was never spawned. The reason
is upstream of migration and signatures: `frontboard.main-display` never
published a layout (13 `publishing nil` timeouts, zero non-nil rows),
SpringBoard composited no scene, and the GPU stack is absent (`Unable to find
IOService AGXAccelerator`; `Failed to initialize Metal or OpenGLES contexts!`).
The port's software framebuffer ran only 16 swaps (487.73–488.70 s) for the
pre-SpringBoard image. All 5,136 previously-unclassified Error/Fault rows were
grouped to ordinary first-boot or hardware-absence causes; none is HFS
corruption or a Setup crash. Detail:
[iOS 27 runtime report](2026-12-06-ios27-n104-product-runtime.md#why-setup-never-reached-the-foreground-completed-analysis).

Conclusion for this build: the blocker is the **CoreAnimation render server
having no GPU compositor**. No pair derivable from the current iOS 27.2 inputs
changes that, so re-flashing this build — from zero or not — reproduces the
same Apple-logo-then-nothing result.

## Correction: reaching the UI on this hardware is demonstrated, on other targets

An absolute "it is impossible" claim was wrong. The UI is reachable on Exynos
hardware once a GPU compositor is brought up, and it has been done on the
closest siblings. Attribution to the authors, not this project:

| Port | Device / SoC / GPU | iOS | Graphics path | UI reached |
|---|---|---|---|---|
| [beyond2lte-ios](https://github.com/orhunnx/beyond2lte-ios) | **SM-G975F / Exynos 9820 / Mali-G76** (our device) | **26.6.2 / 23G90** | partial; no working Mali claimed | **SpringBoard appeared; Settings opens (0099)**; icons/materials wrong; HFS staging rejected |
| [ios-d2s](https://github.com/cappedcat1710/ios-d2s) | SM-N975F / Exynos 9825 / **Mali-G76** (our GPU) | 16.7 | **Mesa Panfrost + Metal bring-up** | lock screen |
| [ios-s9plus-exynos](https://github.com/danstronics/ios-s9plus-exynos) | SM-G965F / Exynos 9810 / Mali-G72 | 16.5 | **OpenGL ES via Mesa/Panfrost** (installed); Metal→Vulkan WIP | SpringBoard + Settings |
| [y2sios](https://github.com/stormtroopxyz/y2sios) | SM-G986B / Exynos 990 / Mali-G77 | 16.5 | **Metal on Mali** (RedwoodMetal → AIR→NIR → Mesa panfrost → RedwoodMali, Panfrost UAPI 1.3) | lock screen |
| [HakiOS](https://github.com/oosexgang/hakios-xnu-kernel) | Snapdragon 780G | 27.2 / 24B119 | **software graphics `gpu=0`** | home screen (RAM-only) |

Two facts matter most:

1. The documented SpringBoard/Settings success **on our exact device** is on
   **iOS 26.6.2 / 23G90**, the build already being acquired here — not the
   iOS 27.2 build this project diverged to. iOS 26 is not harder; on this
   handset it is the better-trodden target.
2. A working compositor for **our exact GPU (Mali-G76)** already exists on the
   near-twin **Note 10+ (Exynos 9825)** via Mesa/Panfrost. That port even
   shares 9820-class driver work (HSI2C). It is the single closest template.

## Refinement: the upstream reaches the UI on the CPU path, not a GPU

A source review of the local `beyond2lte-ios` port (pin `9c6bae4`) changes the
ordering. The port has **no Mali/Panfrost/GPU driver at all** (zero matches for
`panfrost`, `G76`, `agx`, `acpm`, `smc(`); the only graphics code is the CPU
`B2LFramebuffer.cpp` and HID). Yet its own build notes show SpringBoard and
Settings rendering — on the **CPU software path**:

- `docs/build-0095.md`: *"The CPU BGRA path uses sRGB and the source profile's
  conservative **GLES2.0 artwork fallback** rather than an Apple Metal family…
  **no GPU or OpenGL service is registered.**"* It uses the **d94ap (D94)**
  artwork profile (idiom phone, subtype 2868, scale 3).
- `docs/build-0093.md`: CoreImage's `destination too big` failures were fixed by
  reporting correct **IOSurface limits** (selector 13), not by adding a GPU.
- `docs/0094-userspace-findings.md`: remaining issues are **correctness**
  (PosterBoard datastore migration, malformed icons, NULL colorspace, a
  PosterBoardUIServices `_bs_assert_object != nil` assertion), not an absent
  compositor. All on **iOS 26.6.2 / 23G90**.

How this project diverged (from `scripts/prepare-ios27-efi.py` and
`scripts/ios27-n104-integration.py`): it takes the port's `DeviceTree.c` — which
natively emits the D94 product node with `graphics-featureset-class = "GLES2,0"`
— and `transform_device_tree` rewrites it to the **N104 (iPhone12,1)** profile
(model, `target-type`, `display_scale` 3→2, gamut, injected `product-id`) from
the **24B119 / iOS 27.2** tree.

Important correction: the N104 transform's `DT_EDGES` **keep**
`graphics-featureset-class = "GLES2,0"`; it does not switch to a Metal
featureset. So the earlier guess that "the N104 featureset demanded Metal" is
not supported by the code. The confirmed facts are narrower:

- The upstream **displays** SpringBoard/Settings on **D94 + iOS 26.6.2 / 23G90**
  (checkpoint 0099/0100), CPU software path, no GPU.
- The failure measured here is on **N104 + iOS 27.2 / 24B119**: Metal/`AGXAccelerator`
  unavailable and `frontboard.main-display` publishing nil.
- The saved trace alone does **not** isolate whether the decisive variable is
  the iOS version (27.2 vs 26.6.2 render server) or the N104 product/scale
  profile. Both were changed at once.

The engineering consequence is the same either way: reach the UI by adopting
the upstream's proven configuration, not by debugging the N104 / 27.2
divergence.

## Decision

Stop iterating the iOS 27.2 / N104 pair for the UI. Repoint to **iOS UI on the
S10+ via the CPU software-graphics path first, a Mali GPU compositor later**:

1. **Build the port's native, proven displaying configuration**: D94 product
   node (`DeviceTree.c` as written, `graphics-featureset-class = "GLES2,0"`,
   CPU BGRA path) on **iOS 26.6.2 / 23G90**, reusing the acquired 23G90 inputs.
   Concretely, do **not** apply the `ios27-n104-integration` transform or the
   `--n104-product-tree` injection, and do **not** use the 27.2 / 24B119
   userspace. This is upstream checkpoint ~0100 for this device.
2. **Keep the CPU software path intact**: the `GLES2,0` featureset is already in
   the port's `DeviceTree.c`; preserve it, plus the selector-13 IOSurface limits
   (build 0093) and CPU BGRA sRGB compositing through `B2LFramebuffer`.
3. **Iterate correctness**: PosterBoard store init, malformed icons, NULL
   colorspace, the Settings black screen, `hw.targettype`/EventTimingProfiles —
   the upstream's open 0093–0100 items.
4. **Mali-G76 via Mesa/Panfrost is a later upgrade**, not a prerequisite, using
   `ios-d2s` (same GPU) as the primary template and `ios-s9plus-exynos` (same
   Bifrost family, GLES) as the bridge reference.

Explicitly de-scoped for the UI goal: the trust-cache/launch-cache-signature
line of work and the iOS 27.2 «Ciao» chase. They did not gate the screen.

## Honest effort and risk

First UI is **not** a months-long Mali port. It is aligning this project's build
to the upstream's proven **iOS 26.6.2 / D94 CPU software-graphics** configuration
and resolving the remaining artwork/PosterBoard correctness bugs — meaningful
build work, but far smaller. The Mali/Panfrost compositor remains a later
performance/fidelity upgrade. The one authorized flash is best spent on the
**first host-verified 26.6.2 / D94 software-graphics milestone build**, driven
physically by the owner; it will not be a finished phone, and known correctness
bugs may remain on first boot.

## First concrete steps (no device write)

1. Identify, in this project's build machinery, where the product/artwork
   profile (N104 vs D94) and the MobileGestalt `graphics-featureset-class` are
   selected, and how the iOS version (27.2 vs 26.6.2) is pinned.
2. Define the **iOS 26.6.2 / 23G90 + D94 software-graphics** build profile
   (reusing the acquired `ios26-23g90-*` inputs): D94 artwork, GLES2.0
   featureset, selector-13 IOSurface limits, CPU BGRA compositing. Record the
   exact deltas from the current 27.2 / N104 profile.
3. Host-verify that build offline (the project's existing acceptance/test path),
   then prepare it as the single milestone flash, driven physically by the
   owner.
4. Track the upstream correctness items (PosterBoard store, icons, colorspace,
   Settings black screen) as the post-first-UI backlog.
5. Later, for performance/fidelity: pin and license-retain `ios-d2s`
   (Mali-G76), `ios-s9plus-exynos` and `y2sios`; map `ios-d2s`'s Panfrost driver
   against the 9820 device tree. Do not import firmware or proprietary blobs.
