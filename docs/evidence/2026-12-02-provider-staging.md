# First real kernel-provider staging - 2026-12-02

**BearSSL staged; kernel build and provider/link closure remain BLOCKED.**
No generated payload, substitute SDK header or fake crypto provider was supplied.

A fresh owned `out/prepared/kernel-providers-03` was prepared at the existing
port/XNU pins, preserving the earlier verified kernel-only preparation unchanged.
All 59 patches applied again; no iOS image or generator was used.

The official BearSSL repository was fetched at
`7bea48e5e850ab4cafbe68d3765cdaba13a86d6f`, checked clean and retained with its
MIT `LICENSE.txt`. The reviewed upstream `scripts/stage-bearssl.py` was invoked
with that explicit local source, so no script-driven network retrieval occurred.
Its format-2 provider contains **24 files**; all final manifest hashes matched.
A second invocation verified the existing staging without changing it.
Provider-manifest SHA256:
`763654c4600a09534ed70b075e6bba5fb86a3898b05076ef71989daba28285b8`.

## Host-test failure, not a kernel failure

The reviewed upstream `tests/test_aes_provider.py` was run with the actual staged
cipher/adapter sources, Clang 18.1.3 and ASan/UBSan. Its host executable did not
link: `cc_try_abort.c` references **`cc_abort`**, which the test's source list
does not provide. AES vector execution therefore did **not** occur. The MD5
test was not reached and is **NOT_RUN**, not PASS or a skipped green test.

The pinned XNU source does contain a real `osfmk/corecrypto/cc_abort.c`; this is
an omitted host-test input, not proof that the production kernel lacks that
function. No empty abort function was invented, no error branch removed and
`CC_PROVIDES_ABORT` was not disabled to force a link.

Per-file inspection also found corecrypto Internal Use notices alongside the
APSL notice in `cc_try_abort.c`, `cc_abort.c` and related headers. Their licensing/
reuse boundary needs explicit review; a public XNU root licence must not be
treated as blanket clearance for every copied component. No source was imported
into this Git repository or binary redistributed.

BearSSL AES/MD5 staging is not a replacement for the retained `-lcc_kext`
dependency. SDK/KDK use rights, libpthread/HFS SDK headers, AvailabilityVersions,
firehose, generic-arm64 crypto closure and a real XNU compile/link remain open.
No phone operation or spending occurred.
