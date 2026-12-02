# Original security-wrapper equivalence control

The fixed SDK search did not expose the private policy definitions. This
separate experiment asks a smaller question: does an original implementation
of the legacy security-shim flag algorithm generate **exactly the same complete
function text** as the actual 24B119 wrapper already observed?

The original C control:

- Checks both pointer levels and returns 22 for null.
- Preserves the 32-bit argument, adds enable when neither disable/require is set,
  and adds inheritance unless explicitly disabled.
- Writes that value at the measured 32-bit `0xac` field and returns zero.
- Has compile-time offset/scalar/pointer assertions and no includes, calls,
  external dependencies or Apple implementation code.

The algorithm's legacy bit references are the pinned public XNU wrapper and
security-flag enum. Its 32-bit intermediate intentionally differs from the old
wrapper's uint16_t intermediate; only the legacy bit operations are reused.
The owned control is compiled freestanding with native
Clang `-Os`, generic ARM64 / macOS 11 target, without SDK headers, linking or
execution. Its bounded Mach-O object is read only for its single `__text`.
The comparison requires the **entire 60-byte text hash**
`6b3d1d8f2a7a71ef76cff191627df15efa64824073ffbf163ded62be400466ab`,
from the source-identified actual 24B119 observation.

A nonidentical control remains **FAILED** with numeric/hash metadata; it is
not accepted as "probably equivalent." No compiler flags, hash predicates or
input pins may be changed simply to force success. Even exact equivalence
would prove this userspace wrapper's algorithm, **not** the meaning of every
modern kernel policy bit or sanitizer request.

**243 Python tests** pass locally, including mismatch propagation and a caught
comparison-gate-removal mutation. Workflow lint passes; the prior 31 Go checks
are unchanged. Native control compilation/comparison is **NOT RUN**.
No Apple binary/function is executed, no SDK/KDK/image downloaded, no source or
binary artifact uploaded, and no kernel/handset changed.

Manual workflow: `.github/workflows/ios27-spawn-security-control.yml`.
Command:

```sh
python3 scripts/ios27-spawn-security-control.py --output out/ios27-security-control-01
```

## Completed exact native comparison

[Run 46984906788](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46984906788),
source **9531b415c1901cf31ba80b492ab27b4e3040252f**, completed at **22:26:34 UTC**.
All **243 native Python tests** passed; original control compilation returned
zero and its **entire 60-byte text hash exactly matches** the observed 24B119
security-shim wrapper. No compiler/hash predicate was relaxed or retry needed.
There were zero artifacts.

This establishes the actual wrapper's widened legacy bit-operation algorithm
from an original compiled control, not a guessed partial instruction listing.
It does not establish modern kernel policy-bit meanings, sanitizer support,
all spawn descriptor contracts, first-process execution or runtime compatibility.
Neither control nor Apple function was executed.

The [reviewed result](2026-12-02-ios27-spawn-security-control-native-01.json)
matches retained log/report/metadata under
`out/experiments/ios27-spawn-security-control-native-01/`.
