# iOS research on Galaxy S10+ Exynos

Independent research toward **iOS 27 on Samsung Galaxy S10+ SM-G975F/DS**
(`beyond2lte`, Exynos 9820). Not affiliated with Apple or Samsung.

## Status - 2026-12-02

**Documentation bootstrap only. No kernel compiled or iOS boot reproduced by
this project. No installable firmware is provided.**

The owner reports that the experimental handset currently runs stock firmware
with its bootloader unlocked. Its live identity, firmware and partition layout
have not been read in this session. Preserving stock user data is not a goal.

An external project for this exact model reports partial **iOS 26.6.2** boot,
UI and touch. A separate Qualcomm project reports iOS 27.2 boot. Neither is
proof that iOS 27 works on this handset. See the [pinned sources](SOURCES.md).

## Next step

Review the [initial audit specification](SPEC.md): establish whether the
published S10+ baseline can be reproduced, including build dependencies and
licensing, before choosing a hardware experiment or attempting iOS 27.

Read [CONSTRAINTS.md](CONSTRAINTS.md) before contributing. No phone writes are
authorized by repository setup. No upstream code has been imported, and no
project licence has been selected yet; public visibility is not a licence.
