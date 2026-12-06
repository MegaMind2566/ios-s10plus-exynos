# Historical iOS 27.2 startup log audit

The saved logs show a repeatable `DeviceConfigurationAgent` crash and
confirm that the native instruction cache was unavailable in both
HFS-attribute boots. The crash appears well after first scanout in the
boot with matching native events. The reason Setup does not start is
still unresolved.

## Evidence checked

The offline audit rehashed six `launchd` log files: two each from the
[Lockdown](2026-12-04-ios27-lockdown-userspace-display.json),
[framebuffer](2026-12-04-ios27-framebuffer-runtime.json) and
[HFS-attribute](2026-12-05-ios27-hfs-attributes.md) variants. A separate
bounded offline decode checked all **318,788 rows** across the four saved
HFS-attribute traces using the same pinned decoder and retained string
dictionaries. The input files matched their recorded hashes before and
after decoding. This covers the saved files; unflushed or undecoded
events can still be missing.

Timings below use the recovered 500/13 ns per tick ratio. The conversion
from the pinned decoder's [timesync mapping][timesync] agrees with the
kernel's four embedded timestamps to within 11 ticks. Boot IDs, process
IDs and raw events remain private.

## Repeated daemon crashes

`launchd` records six distinct `DeviceConfigurationAgent` spawns followed by
six `SIGTRAP` exits in one framebuffer rotation, and five spawns followed
by five `SIGTRAP` exits in one HFS rotation. Both rotations log restart
throttling. In the corresponding HFS trace group, all five spawned
processes have the same Swift fatal error as their last saved event. The
captured reason includes an invalid or unavailable state; the failing
operation has not been independently established.

The first saved event from this agent in HFS group 1 occurs at **3,332.719 s**
on the continuous clock, **2,684.398 s after first scanout**. The first
saved incomplete-Setup hold in that boot occurs at **681.443 s**. The
verified original launch cache declares eight endpoints for
`DeviceConfigurationAgent` and nine for `deviceconfigurationd`, with no
overlap. The retained startup selection has no exact request to the
agent's eight endpoints from `budd`, `SpringBoard` or `backboardd`. A link
to the continued Setup hold remains unproven.

The same six `launchd` files contain eleven `terminusd` `SIGTRAP` exits
and five `chronod` `SIGABRT` exits. In the framebuffer and HFS pairs,
each saved `chronod` abort is followed by a new spawn and occurs about
100 seconds after the preceding spawn. The inspected native traces do
not identify a media failure as the abort's trigger on this handset.

## Startup and compatibility

| Saved event | HFS group 1 | HFS group 2 |
|---|---:|---:|
| SYSTEM auxiliary console rejected (`EINVAL`) | 48.811 s | 48.880 s |
| Native cache unavailable; software emulation retained | 49.091 s | 49.339 s |
| First saved `backboardd` event | 518.094 s | 341.337 s |
| First physical scanout | 648.321 s | 463.574 s |
| `host_statistics64` count warnings | 1,300 | 564 |
| Count warnings before first scanout | 2 | 1 |

Both boots also report the provisioned native-cache file unavailable
(`-1`). In the [pinned startup path][aux], this report follows the shared
partition layout check and can originate in several file or volume checks.
The [pre-init gate][cache] then leaves emulation active without starting the
worker. This confirms the missing acceleration and persistent console;
neither the precise storage predicate nor the elapsed cost of emulation
is established by these logs.

All 1,864 saved `host_statistics64` warnings report a request count of
104 against the kernel's 62 `integer_t` units. Caller names match the
verified original launch-cache executables: 1,857 warnings from
`cameracaptured` and seven from `PerfPowerServices`. The
[pinned kernel implementation][vm-stats] logs the larger count and writes
its supported structure and return count. The warning supplies no
evidence of an overrun or a long wait. Only three of the saved warnings
precede first scanout.

The bounded recheck still found no explicit foreground Setup launch
failure. `mobileactivationd` reports the missing `bootManifestHash` once
per boot, before first scanout in group 1 and after it in group 2. That
message does not identify a failed Setup launch. The
[installed CPU-display variant](2026-12-05-ios27-software-edr.md) measures
native PID 1 spawn entry and return for Setup and other fixed targets; its
handset runtime is separate from this historical audit.

Context7 was unavailable; the kernel and decoder behavior above was
checked against the pinned source.

[timesync]: https://github.com/mandiant/macos-UnifiedLogs/blob/09e6e6e43098a71d48250af552d732f630929208/src/timesync.rs#L124-L197
[aux]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/bsd/dev/b2l_ufs_disk.c#L394-L449
[cache]: https://github.com/orhunnx/beyond2lte-ios/blob/9c6bae4dab4345ff537b1fc2c9de90ae01362c4b/xnu-overlay/bsd/kern/b2l_native_cache.c#L298-L305
[vm-stats]: https://github.com/apple-oss-distributions/xnu/blob/ac9718fb1af618d5ce8678d0dc6e8a58f252216f/osfmk/kern/host.c#L821-L968
