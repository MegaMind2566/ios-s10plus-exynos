#!/bin/bash
# Build libb2l-inject.dylib for arm64e / iOS 27.2 (24B119). Runs on the CI macOS
# runner (Xcode 27). Original build recipe; no Apple binary is redistributed.
#
# dyld rejects a classic-binding arm64 Mach-O inside an arm64e process. The
# working route (HakiOS Documentation/darwin26-boot.md item 4): compile arm64
# with chained fixups, rewrite the Mach-O cpu subtype to arm64e (0x80000002),
# then ad-hoc sign with ldid -S.
set -euo pipefail
cd "$(dirname "$0")"

OUT=${OUT:-libb2l-inject.dylib}
SDK=$(xcrun --sdk iphoneos --show-sdk-path)
INSTALL_NAME=/usr/local/libexec/libb2l-inject.dylib

# Chained fixups (DYLD_CHAINED_PTR_64) so dyld's arm64e loader accepts it.
xcrun --sdk iphoneos clang \
	-arch arm64 \
	-isysroot "$SDK" \
	-dynamiclib \
	-Wl,-fixup_chains \
	-install_name "$INSTALL_NAME" \
	-O2 -Wall -Wextra \
	-o "$OUT" \
	libb2l-inject.c

# Set the Mach-O header cpu subtype to arm64e (CPU_SUBTYPE_ARM64E with the
# pointer-auth ABI bit): cputype stays CPU_TYPE_ARM64 (0x0100000c), subtype
# becomes 0x80000002. Rewrites only the two header words; no load command moves.
python3 - "$OUT" <<'PY'
import struct, sys
p = sys.argv[1]
b = bytearray(open(p, "rb").read())
magic = struct.unpack_from("<I", b, 0)[0]
assert magic == 0xFEEDFACF, f"not a 64-bit little-endian Mach-O: {magic:#x}"
cputype = struct.unpack_from("<i", b, 4)[0]
assert cputype == 0x0100000C, f"not CPU_TYPE_ARM64: {cputype:#x}"
struct.pack_into("<I", b, 8, 0x80000002)   # cpusubtype = arm64e + PTRAUTH ABI
open(p, "wb").write(b)
print(f"{p}: cpusubtype set to arm64e (0x80000002)")
PY

# Ad-hoc sign (the kernel's code-sign bypass admits it; ldid writes the blob).
ldid -S "$OUT"
echo "built $OUT:"
file "$OUT" || true
