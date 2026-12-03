# Verifier error-unwind allocation repair

The original sanitized verifier leaked 32 bytes when it correctly refused an
uninitialized journal. `require()` uses longjmp; success-only local frees were
therefore skipped. Merely moving five `Fork` values would still miss partial
`fork_parse` allocations and B-tree recursion/map buffers.

## Original code, private derivative

`hfs-verify-memory.h` adds a per-check ownership list around the existing
malloc/calloc/realloc/free operations. Failed realloc retains the old allocation
in the list even if a caller overwrites its pointer; failed tracking/data
allocation leaves no orphan. Explicit frees untrack objects and final cleanup
reclaims any allocations abandoned by longjmp. Unknown/double frees abort,
instead of being silently ignored.

`prepare-hfs-verify-memory.py` accepts only the exact pinned verifier SHA256,
checks every allocation-call count/anchor, preserves the root context allocator
and every original `require(...)` expression byte-for-byte, and refuses changed
or already repaired inputs. It transforms only a fresh private source copy.
The clean original Git checkout, GPL notice, baseline ELF and failed logs remain
intact. No third-party source tree or image was imported into project Git.

## Verification actually run

- Two Python source-shape/digest/refusal tests; full suite **298 passed**.
- Original C allocator/failure/overflow/longjmp controls: GCC C99, Wall/Wextra/
  Werror/pedantic, fatal ASan/UBSan and LSan enabled; passed.
- Cleanup-removal mutation: original C control fails as intended.
- Real source-bound sanitized derivative built successfully.
- Six inert filesystem cases: invalid signature, partial fork overflow, invalid
  B-tree map, invalid leaf kind, unchanged journal need-init refusal, and a
  genuinely formatted **unjournaled** positive control.
- All five negative cases retain their exact original refusal; positive exits
  zero; all six have unchanged input hashes and no sanitizer diagnostic.

Baseline journal/map/leaf cases reproduce leaks. The first experimental harness
incorrectly expected a leak diagnostic on a fourth, partial-fork case; it failed
and is retained. The diagnostic was absent there, not proof of no orphaned
ownership: conservative stack reachability can affect leak reports. The generic
allocator controls assert the ownership list empties independently of LSan.

See [reviewed exact source/binary/case evidence](2026-12-03-hfs-verifier-memory-fixed.json).
Private records: `ios27-hfs-verify-memory-fix-01`, original fixture cases in the
approved workspace's `hfs-verify-regression-01`.

The journal is still uninitialized and still refuses. This repair grants no
journal initialization/replay, file-copy fidelity, populated-root, iOS runtime
or flash acceptance. No Apple input, driver, mount or handset was modified.
