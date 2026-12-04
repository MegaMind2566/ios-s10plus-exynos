# Secure Download and stock AVB — SM-G975F, 2026-12-04

**No `Enabled` → `Off` transition established.** The
[existing Download screen](2026-12-04-stock-pit-selection-and-download-info.json)
already showed `OEM LOCK: OFF(U)` together with `Secure Download: Enabled`.
The 08:54:52 UTC offline inspection used only the four previously extracted,
SHA256-pinned `G975FXXUHHXJ1` stock components. No new handset observation,
mode change, image write or archive extraction occurred.

| Input | Read-only observation |
| --- | --- |
| `sboot.bin` | One ASCII `Secure Download : Enabled` literal; no `Disabled` or `Off` literal in the same display-label pattern. This is a string scan, not proof of how S-Boot chooses the runtime display or enforces Download policy. |
| `vbmeta.img` | AVB header flags are zero. The top-level hash descriptor for BOOT matches the first **45,058,848** bytes of the retained stock BOOT using the descriptor's salted SHA-256. |
| `recovery.img` | The top-level `vbmeta` links RECOVERY with a chain descriptor, not a direct hash descriptor. The AVB footer points to 2,112 embedded metadata bytes; the embedded key agrees with the chain descriptor and the salted SHA-256 matches the first **61,809,440** stock RECOVERY bytes. |

No top-level hash, hashtree or chain descriptor names USERDATA. This does not
rule out Samsung's own controls during Download writes or assign a cause to the
[interrupted transfer](2026-12-04-partial-userdata-transfer-failure.json).
Truncated metadata, an out-of-bounds descriptor and an incorrect digest were
refused in memory. Samsung signature trust and actual device partition contents
were not verified by these checks. No keys or raw bytes were exported.

Format reference: [AOSP AVB at `1f12696`](https://android.googlesource.com/platform/external/avb/+/1f12696affb6f715964dd5495073d61b1fde76fd),
`libavb/avb_{vbmeta_image,descriptor,hash_descriptor,chain_partition_descriptor,footer}.h`
and the salted-hash verification in `libavb/avb_slot_verify.c`. Its metadata
flags govern AVB verification; they do not define a Samsung Download switch.

[Team Win's `beyond2lte` page](https://twrp.me/samsung/samsunggalaxys10plus.html)
describes the stock AVB constraint for booting TWRP. The
[LineageOS guide for the same model](https://wiki.lineageos.org/devices/beyond2lte/install/)
documents Download installation of its own recovery and then ADB sideload from
recovery. Neither guide uses `Secure Download: Off` as a prerequisite or
documents a transition to it. Recovery-based transport is a separate option;
it has not been run with this project's 32-GiB root and matched BOOT.
