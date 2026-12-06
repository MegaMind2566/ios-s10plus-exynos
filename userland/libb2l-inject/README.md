# libb2l-inject

The software-render bring-up library the kernel's `b2l_exec_inject` hook
(`scripts/ios27-root-build.py`, `transform_exec_inject`) inserts into
**backboardd** on iOS 27.2 (24B119) when the kernel is booted with
`b2l_inject=1`. Fase 0a of the UI injection spike
(`docs/evidence/2026-12-06-ios27-ui-injection-fase0-design.md`).

Original code; it calls only Apple's own public/stub APIs. No Apple binary is
redistributed here, and the stock iOS root it is placed into stays private.

## What it does (Fase 0a)

1. **Proves the mechanism.** Its constructor writes a marker file
   `/private/var/tmp/b2l-inject-ran-<pid>.txt` (falling back to `/tmp`). If a
   later TWRP read finds that file, injection worked end to end: the kernel's
   `DYLD_INSERT_LIBRARIES` reached dyld, dyld honoured it on the backboardd
   platform binary (AMFI stand-in permitting), the unsigned dylib mapped, and
   its constructor ran. This proof does not depend on the log pipeline.
2. **Attempts the real fix.** In backboardd it starts libEDR's server
   in-process (`EDRServerStartService` + `EDRServerAddMainDisplay(1)`) so
   CoreAnimation stops stalling on libEDR (our boot showed 9,268 "EDR retry"
   events). The Metal-device removal and `CA::WindowServer` vtable fixes are
   Fase 0b.

## Build (arm64e, 24B119) — runs on the CI macOS runner (Xcode 27)

dyld refuses a classic-binding arm64 Mach-O inside an arm64e process
("bad bind opcode 0x00"). The working recipe, from HakiOS
`Documentation/darwin26-boot.md` item 4: build arm64 with **chained fixups**,
set the Mach-O cpu subtype to **arm64e** (`0x80000002`), then `ldid -S`.

```
./build.sh            # writes libb2l-inject.dylib (arm64e, ad-hoc signed)
```

See `build.sh` for the exact commands. The output must be placed at
`/usr/local/libexec/libb2l-inject.dylib` in the flashed root image (the path
baked into the kernel hook), using the port's existing owned-library publisher
(root-owned, no-follow, sync-before-publication), as proposed for the port's own
compat dylibs in `docs/0101-runtime-compat-review.md`.

## Not yet wired

The CI build of this dylib and its placement into the root-image pipeline are
the remaining Fase 0a integration steps; this directory holds the source and
the host build recipe only.
