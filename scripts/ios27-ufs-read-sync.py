#!/usr/bin/env python3
"""Stage one host-tested B2L UFS transport source in a new directory."""
import argparse
from hashlib import sha256
from pathlib import Path


SOURCE_NAME = "b2l_ufs_transport.c"
SOURCE_SHA256 = "d501b8c61583ea262a0596de19d5c2ff97274c72ffe759025eb7b853658d4e1e"
PREPARED_SHA256 = "4d49bc1a2d68069aee38d2823585adc32ccd06e9749d2cb39af96b26cc7d2b7b"


def adapt(source):
    if sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("unexpected UFS transport source")
    text = source.decode("utf-8")
    text = text.replace("static void native_sync(void *unused,int completed)\n{\n    (void)unused;",
                        "static void native_sync(void *context,int completed)\n{\n"
                        "    const uint32_t span = context ? *(const uint32_t *)context : B2L_UFS_DMA_SIZE;")
    text = text.replace("PoC_DcacheRegion(host.dma,B2L_UFS_DMA_SIZE);", "PoC_DcacheRegion(host.dma,span);")
    text = text.replace(
        "    error=b2l_ufs_execute(&host.io,tr,ucd,(uint8_t)host.geometry.lun,0);",
        """    /* The descriptor builder has validated bytes and set every PRDT entry.
     * A block read uses the descriptor prefix and only its declared data.
     * Keep the full synchronization for all other commands and for takeover. */
    uint32_t span = B2L_UFS_DMA_SIZE;
    if (cdb[0] == 0x28 || cdb[0] == 0x88) {
        span = B2L_UFS_DATA_OFFSET + bytes;
    }
    struct b2l_ufs_io io = host.io;
    io.context = &span; /* Only native_sync uses it, during this synchronous call. */
    error=b2l_ufs_execute(&io,tr,ucd,(uint8_t)host.geometry.lun,0);""")
    candidate = text.encode("utf-8")
    if sha256(candidate).hexdigest() != PREPARED_SHA256:
        raise ValueError("unverified UFS transport result")
    return candidate


def stage(source, output):
    if source.is_symlink() or not source.is_file():
        raise ValueError("expected a regular UFS transport source")
    with source.open("rb") as stream:
        candidate = adapt(stream.read(11134 + 1))  # length of the pinned source plus EOF check
    output.mkdir(mode=0o700)
    partial = output / (SOURCE_NAME + ".partial")
    with partial.open("xb") as target:
        target.write(candidate)
    if partial.read_bytes() != candidate:
        raise OSError("staged UFS transport readback mismatch")
    partial.rename(output / SOURCE_NAME)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new staging directory")
    args = parser.parse_args()
    stage(args.source, args.output)
