#!/usr/bin/env python3
"""Acquire only the fixed AppOS component privately; never mount or execute it."""

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import urllib.request
import zipfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("appos_common_input", ROOT / "scripts/ios27-input-probe.py")
input_probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(input_probe)
check = input_probe.check
MEMBER = "141-08824-244.dmg"
MEMBER_OFFSET = 7985954887
MEMBER_BYTES = 16777216
COMPRESSED_BYTES = 8962415
MEMBER_SHA384 = "2ba33eb6964dba7ac3a139ba8946e1ead45e1e4ae373bfcc2f27c72b3dc29bfe5a1ad5898cb2dc1ba90be40e063dc5e7"
MANIFEST_SHA256 = "8de323d663b8fcb69b7bc852be5a43cecfe5a3235577c81fcd4c56cba62289b2"
ZIP_ENTRIES = 122


class ArchiveRanges(io.RawIOBase):
    def __init__(self):
        super().__init__()
        self.position = self.requests = self.fetched = self.reserved = 0
        self.opener = input_probe.apple_opener()

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.position

    def seek(self, offset, whence=0):
        check(whence in (0, 1, 2), "appos_seek_refused")
        base = (0, self.position, input_probe.RESTORE_SIZE)[whence]
        position = base+offset
        check(0 <= position <= input_probe.RESTORE_SIZE, "appos_seek_refused")
        self.position = position
        return position

    def read(self, size=-1):
        if size < 0:
            size = input_probe.RESTORE_SIZE-self.position
        size = min(size, input_probe.RESTORE_SIZE-self.position)
        if size == 0:
            return b""
        check(0 < size <= 8 << 20 and self.reserved+size <= 16 << 20 and self.requests < 24,
              "appos_range_budget_refused")
        end = self.position+size-1
        request = urllib.request.Request(input_probe.IPSW_URL, headers={
            "Range": f"bytes={self.position}-{end}", "Accept-Encoding": "identity",
        })
        self.requests += 1
        self.reserved += size
        with self.opener.open(request, timeout=40) as response:
            check(response.status == 206 and response.geturl() == input_probe.IPSW_URL
                  and response.headers.get("Content-Range") == f"bytes {self.position}-{end}/{input_probe.RESTORE_SIZE}"
                  and response.headers.get("Content-Encoding", "identity") == "identity",
                  "appos_range_response_refused")
            data = response.read(size+1)
        check(len(data) == size, "appos_range_length_refused")
        self.position += size
        self.fetched += size
        return data


def acquire_member(archive, output, observed=None):
    infos = archive.infolist()
    matches = [item for item in infos if item.filename == MEMBER]
    check(len(infos) == ZIP_ENTRIES and len(matches) == 1, "appos_zip_identity_refused")
    item = matches[0]
    check(item.header_offset == MEMBER_OFFSET and item.compress_type == zipfile.ZIP_DEFLATED
          and item.flag_bits == 0 and item.file_size == MEMBER_BYTES
          and item.compress_size == COMPRESSED_BYTES, "appos_zip_member_refused")
    partial, accepted = output / "AppOS.dmg.partial", output / "AppOS.dmg"
    check(not partial.exists() and not partial.is_symlink() and not accepted.exists()
          and not accepted.is_symlink(), "appos_output_exists")
    digest, count = hashlib.sha384(), 0
    with partial.open("xb") as target, archive.open(item) as source:
        while chunk := source.read(1 << 20):
            count += len(chunk)
            check(count <= MEMBER_BYTES, "appos_output_size_refused")
            digest.update(chunk)
            target.write(chunk)
    if observed is not None:
        observed.update(actual_member_bytes=count, actual_member_sha384=digest.hexdigest())
    check(count == MEMBER_BYTES and partial.stat().st_size == count, "appos_output_size_refused")
    check(digest.hexdigest() == MEMBER_SHA384, "appos_manifest_digest_mismatch")
    with partial.open("rb") as stream:
        prefix = stream.read(64)
        stream.seek(-min(512, count), 2)
        footer = stream.read(4)
    # Create the accepted name atomically without overwriting an intervening file.
    os.link(partial, accepted)
    partial.unlink()
    return {
        "bytes": count, "sha384": digest.hexdigest(), "zip_crc_checked": True,
        "manifest_digest_matched": True, "udif_footer_present": footer == b"koly",
        "apfs_container_magic_present": prefix[32:36] == b"NXSB",
        "filesystem_mounted": False, "image_signature_verified": False,
    }


def collect(output):
    output = Path(output)
    if output.exists() or output.is_symlink():
        return {"status": "FAILED", "error": "appos_output_exists"}
    output = output.resolve()
    if output == ROOT / "out" or not output.is_relative_to(ROOT / "out"):
        return {"status": "FAILED", "error": "appos_output_refused"}
    if shutil.disk_usage(ROOT).free < 2*MEMBER_BYTES+(64 << 20):
        return {"status": "FAILED", "error": "appos_disk_space_refused"}
    output.mkdir(parents=True, mode=0o700)
    report = {
        "status": "FAILED", "scope": "fixed-appos-private-complete-component-only",
        "product_version": "27.2", "product_build": "24B119", "product_type": "iPhone12,1",
        "physical_zip_member": MEMBER, "manifest_sha256": MANIFEST_SHA256,
        "full_ipsw_downloaded": False, "binary_exported": False, "image_executed": False,
        "filesystem_mounted": False, "populated_root_exists": False,
        "phone_access": False, "licence_clearance": "NOT_CLAIMED", "flash_clearance": "BLOCKED",
    }
    remote = ArchiveRanges()
    observed = {}
    try:
        with zipfile.ZipFile(remote) as archive:
            report["component"] = acquire_member(archive, output, observed)
        report["status"] = "FIXED_APPOS_BYTES_VERIFIED"
    except input_probe.build.ProbeError as error:
        report["error"] = str(error)
    except (OSError, ValueError, zipfile.BadZipFile, zlib.error):
        report["error"] = "appos_io_or_zip_error"
    finally:
        report.update(range_requests=remote.requests, fetched_bytes=remote.fetched)
        if observed:
            report["component_observation"] = observed
        remote.close()
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    return report


def main(argv=None):
    parser = input_probe.build.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = collect(parser.parse_args(argv).output)
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "appos_io_error"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "FIXED_APPOS_BYTES_VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
