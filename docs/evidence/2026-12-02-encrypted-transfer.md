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

The new GitHub delivery workflow is not yet implemented or dispatched. The old
native/diagnostic workflows still export zero binary artifacts.
