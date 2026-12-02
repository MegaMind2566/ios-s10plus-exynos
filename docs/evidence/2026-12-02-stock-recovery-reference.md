# Owner-supplied stock recovery reference - 2026-12-02

The owner identified the local Odin folder's firmware as the currently installed
original. This is owner-reported handset state, not a live firmware read.
Only local files were inspected; Odin and its DLLs were not executed or uploaded.

## Actual archive checks

The four AP/BL/CP/CSC archives consistently identify **G975FXXUHHXJ1** /
CSC **G975FOXMHHXJ1**, QB/RBS build **86559650**. All four complete file SHA256s
were computed and each appended MD5 matched the actual **tar plus RBS metadata**
prefix. File size/mtime were unchanged during the reads.

| Archive | Bytes | Complete-file SHA256 |
| --- | ---: | --- |
| AP | 6,399,570,110 | `15a45ba3879e0dd7effbee6f691dfba880262aa371a487eb6f9b6cbcf3ef2508` |
| BL | 6,062,257 | `768870ba385c7ba6378f75375b71d171b034759cc40992debb329b083d2bf94d` |
| CP | 28,068,029 | `4e5bdb6e7acaecacc5ead09d9c8555c29f7ce6bc5f91528b328b53b35de88ed0` |
| CSC | 508,426,424 | `e8263497729c7018f5b459b0154a9c46e7714a3f0c77488438fc551e65bb28ce` |

MD5 is a legacy corruption check, **not Samsung authentication**. The initial
inventory's flat-file-only assumption rejected the ordinary `meta-data`
directory and its FOTA member. A second bare-MD5/alignment assumption rejected
Samsung's RBS descriptor. Both failures and the actual member/footer diagnostics
were retained privately; the final comparison used the observed exact layout.
No firmware bytes, PIT, original archive or raw diagnostic was added to Git.

## Bounded actual component reads

Only stock BOOT, recovery, vbmeta, S-Boot and the CSC's
`BEYOND2LTE_EUR_OPEN.pit` were selected by exact member names and bounded reads.
The existing Linux **liblz4 1.9.4**, with its retained BSD notice, decoded each
complete single LZ4 frame with its content checksum enabled. No tool/driver was
installed. Real original-fixture round-trip and header-corruption, truncation,
trailing-byte and output-ceiling negative controls preceded those reads.
Stock code was never executed.

- BOOT: **57,671,680 bytes**, Android v1 / 2048-byte pages, empty ramdisk/second.
  SHA256 `375d1c68faa9ea6e5b248b40169744332ce0063c17afebb77335f26cc8c9c596`.
- Recovery: **67,633,152 bytes**, Android v1 / 2048-byte pages.
  SHA256 `45808709748a2ef6283ab59b51c63f25b0277069d807abfbd5b3e3573740cc89`.
- S-Boot: **4,194,304 bytes**, expected `G975FXXUHHXJ1` build string present.
- vbmeta: **9,552 bytes**, AVB magic present. No signature or trust-chain
  verification was performed, and no vbmeta/security setting was changed.

## Offline PIT reference, not live capacity

The **6,224-byte** PIT has the expected magic, **41** bounded legacy-format
entries and **784 uninterpreted trailing bytes**; its signature is unverified.
SHA256 `b206269e17a668ef8d5ad3a8e2bb439fff676275c4ce43196f5f1a382205931a`.

The BOOT entry is partition identifier **14**, device type **8**, block count
**14,080**, flash filename `boot.img`. A 512-byte-unit assumption was deliberately
not accepted: the stock BOOT and recovery lengths independently equal their
respective counts times **4096**. That supports a **57,671,680-byte offline BOOT
reference**, not a current device read or universal PIT-unit rule.

The complete baseline candidate fits that reference with **34,119,304 bytes**
to spare. The independent inspector still returns flash clearance **BLOCKED**.
No PIT was sent to the phone and no repartition operation is proposed.

## Recovery boundary

The unchanged full stock set and separately checked original BOOT now exist
locally as concrete recovery **inputs**, rather than a hypothetical download.
The bundled Odin executable was only hashed and queried for Authenticode status:
**NotSigned**. It was not executed, audited or declared malicious/safe based on
that result. A bundled executable's presence is not a verified recovery channel.
Actual live model, rollback/SWREV compatibility, PIT/layout and a working
restoration transport still require verification. The supplied set is not proof
that a restoration was tested. Do not select BL/CP/CSC, repartition, downgrade,
wipe or touch EFS/calibration merely because the files are available.

Private records and extracted bytes remain in
`out/experiments/stock-firmware-01/`; no handset write or mode/driver change ran.
