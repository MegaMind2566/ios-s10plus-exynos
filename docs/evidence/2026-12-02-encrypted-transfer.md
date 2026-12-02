# Encrypted delivery preparation - 2026-12-02

The owner asked to work on GitHub and remove traces later. Removing artifacts or
runs cannot guarantee erasure of logs, caches, backups or external copies.
The bounded route publishes **only ciphertext**, never a plaintext kernel,
firmware, SDK/KDK or private identity. Historical failed evidence is not erased.
No actual kernel has been transferred at this checkpoint.

## Selected tool and local key

age **1.4.0**, source `27282b6f4feedd127d810e21e119d1ca61fcbadb`, was selected
after reviewing its release notes, CLI documentation and hybrid-recipient source.
It now defaults to native **ML-KEM-768 + X25519** identities. The transfer requires
`AGE_PQC_REQUIRED=YES`, supports only the bounded `age1pq1...` native recipient
shape and does not execute plugins or use passphrases.

Official release assets were size/SHA256-verified and retained locally:

| Archive | Bytes | SHA256 |
| --- | ---: | --- |
| Windows amd64 ZIP | 20,272,849 | `127128b0b996b289f83515cf623665c720260cbfbb3546fbf5954e5f50b7b45f` |
| Darwin arm64 tar.gz | 18,128,277 | `4df1e454ac5385da12332df159e74c1c834cd59aac80dc084d0dcac3a9ce4876` |

Only the selected executable/keygen and bundled BSD-style age/Go notices were
extracted on Windows; no plugin or installer ran. Release digests establish
integrity against the pinned metadata, not a complete binary audit or verified
Sigsum transparency proof. No Sigsum-verification claim is made.

One hybrid identity was generated under ignored
`out/private-transfer/recipient-01/`, with a new owner-only Windows directory ACL.
The private identity was not printed, committed or uploaded. The public recipient
has 1,959 characters; only its fingerprint is eligible for public evidence:
`f3c7ce95fd5baf66c3ed9e4b030c2a39bd48e993418644f5e5c680b9601339d4`.
The public recipient itself is intentionally sent as the workflow input and may
appear in GitHub metadata; it is not a secret. The private identity is never
sent to GitHub.

## Actual encryption and failure controls

The real pinned Windows tools encrypted/decrypted an original non-kernel fixture
successfully. A modified ciphertext was rejected. An initial assumption that
failed decryption would leave no output was **false** for a multi-chunk payload:
the failed command left **65,536 partial plaintext bytes**. That private failure
and recheck were retained, not treated as successful authentication.

The original `scripts/kernel-transfer.py` therefore decrypts into an owned
`candidate.partial` and requires **command success plus complete expected
hash/size/header checks** before exclusively creating `kernel.macho`. It never
overwrites an existing output. A failed authentication leaves private evidence
but no accepted kernel filename.

The helper was then exercised with the real age tools and a separate original,
explicitly non-loadable Mach-O-header fixture. Actual round-trip passed; tampering
failed, and the partial candidate was not published as a kernel. The private key
remained local. These are cryptographic/transfer controls, not XNU or phone tests.

Seven new offline boundary tests use non-cryptographic fixtures and mocked tool
execution only where command outcomes need injection. They verify recipient
shape, digest gates, exclusive output, command failures, plaintext-as-ciphertext
refusal and complete authentication before local publication. They do not
substitute for the separately executed real-tool controls.
GREEN: **138 project tests**, zero skipped. A deliberate removal of the age exit
status gate was detected even when the failed command left a ciphertext-shaped
file. No private-key material or generated file is staged for publication.

## Encrypted-only workflow implementation

The separate `private-kernel-delivery.yml` is manual, public-repository-only,
standard/free `xcode-27`, and has read-only contents permission. It accepts only
the public recipient through an environment value, never shell interpolation,
private keys or project secrets. The old workflows still export zero binaries.

The original driver verifies the exact Darwin archive/executable/notice digests,
extracts only `age` and its notice without plugins/installers, and checks the
recipient with actual empty-input encryption **before** the expensive build.
It then requires complete baseline build/parser acceptance, exact source pins,
unchanged inputs and a fresh current kernel-hash readback. The age executable is
rehashed after the build. Plaintext never enters the artifact-upload directory.

Only the exact `sealed/kernel.age` file can be uploaded by pinned
upload-artifact v7.0.2, with one-day retention, no overwrite/hidden files and
error on absence. Upload is unreachable after a failed build or encryption step.
The trusted hosted build runner necessarily handles plaintext while building;
encryption protects the stored artifact, not against a malicious build host.

The real pinned Darwin archive was also exercised locally through the actual
safe extractor; its executable/notice hashes matched and no plugin was extracted.
Darwin execution and the GitHub upload/receipt are still pending. No actual
kernel has been transferred or ciphertext artifact uploaded yet.
The nine new delivery/archive/workflow tests passed after RED on the absent
driver. **147 full project tests** passed, zero skipped; all workflows passed
lint. A deliberate plaintext-upload path mutation was rejected. The actual
local public recipient also passed the real age checksum/encoding preflight.

## Dispatch and bounded artifact receiver

The encrypted-only workflow was dispatched as
[`46881723402`](https://github.com/MegaMind2566/ios-s10plus-exynos/actions/runs/46881723402)
at source `44119c90fd8ad892528190ebf3dafa214406d75e`. All 74 tracked files at
that commit were byte-compared with the published files. Only the public
recipient was sent; the private identity remains local. The job result and actual
artifact receipt are pending; dispatch itself does not prove delivery.

The local ZIP receiver now bounds the downloaded archive/member size, requires
exactly one regular `kernel.age` entry, rejects supplied paths/symlinks/extra
files and verifies ZIP CRC plus the run's expected ciphertext hash/size. It writes
only to a fresh owned directory and never extracts archive-supplied paths.
Four focused tests were observed RED before implementation. GREEN: 11 focused /
**151 full project tests**, zero skipped. Removing the ciphertext digest gate
was detected by the receipt test. These are local receiver changes; the dispatched
job still uses its original 147-test source, not this later receiver revision.

## Completed actual delivery and exact-artifact deletion

Run **46881723402** completed successfully at **12:53:46 UTC**. The preserved
actual metadata/log/report confirm its dispatch commit, **147 native tests**,
all build phases, unchanged source inputs and real-loader parser acceptance.
The [reviewed delivery record](2026-12-02-kernel-delivery-01.json) records this
run's own hashes; neither earlier kernel hash was substituted.

Exactly one `sealed-kernel` artifact existed: **15606371110**. Its bounded ZIP
download matched GitHub's archive digest; its single `kernel.age` also matched
the driver's independent ciphertext size/hash and selected recipient fingerprint.
The pinned Windows age executable authenticated the complete file into the
owner-only local output. Plaintext size/hash/header all matched the same run.
No private identity or plaintext was uploaded.

The actual delivered kernel was then checked locally using the unchanged pinned
EFI parser compiled with fatal ASan/UBSan on Linux x86_64. It accepted the same
**10 segments and entry/span** as the native runner. A copy with corrupt magic
was rejected with exit 1 / parser result -1; the received original remained
unchanged. This is parser execution, **not execution of the ARM64 kernel**.

Only after these checks, artifact **15606371110** was deleted at **12:57:13 UTC**:
DELETE returned **204**, subsequent GET returned **404**, and that run's artifact
list returned **zero**. No historical run, source history or failed evidence was
deleted. This verifies removal from the artifact API, not erasure of logs,
caches, backups or external copies. The private identity and local evidence
remain protected and retained.

A subsequent strict Windows ACL recheck found that the newly created receipt
child directory had a separate protected DACL rather than inheriting the
owner-only private parent. The private identity's ACL was already owner-only.
Only that owned receipt directory and its three known output files were changed
to inherit the protected parent. Final checks passed for identity, kernel and
packaged outputs; kernel hashes/content were unchanged. The initial ACL failure,
bounded diagnostic and repair result are retained privately. No key contents
were read/exported during the ACL check.
