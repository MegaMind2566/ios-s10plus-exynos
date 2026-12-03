#!/usr/bin/env python3
"""Verify fixed private root input components; never decrypt, mount or flash."""

import hashlib
import http.client
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import struct
import urllib.error
import urllib.request
import zipfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_appos_input", ROOT / "scripts/ios27-appos-input.py")
appos = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(appos)
input_probe, check = appos.input_probe, appos.check
CHUNK = 8 << 20
ZIP_ENTRIES = 122
MEMBERS = (
    {"component": "OS", "member": "141-08279-215.dmg.aea", "bytes": 7985954816,
     "header_offset": 0, "data_offset": 71, "reference_domain": "authenticated_plaintext",
     "sha384": "bb23531277f5ce2cce19b17b75f3e1d66f3c6bb198bf102487ce0c1d3d413cf2c843d2aff2a3d123e5adabdacecf0f88"},
    {"component": "SystemOS", "member": "141-10128-227.dmg.aea", "bytes": 2415919104,
     "header_offset": 8184688692, "data_offset": 8184688763, "reference_domain": "authenticated_plaintext",
     "sha384": "c1977c620af42bfe23ea5f6db5560c787a7d47d3daebbc21feeedba3ad3e6cf4d772d0bd3dde953df5d1b98ee829ffd4"},
)


def checked_workspace(workspace):
    workspace = Path(workspace)
    check(workspace.is_dir() and not workspace.is_symlink()
          and workspace.resolve() == workspace.absolute(), "root_workspace_refused")
    marker = workspace / ".workspace-owner.json"
    check(marker.is_file() and not marker.is_symlink() and marker.stat().st_size <= 4096,
          "root_workspace_marker_refused")
    record = json.loads(marker.read_text(encoding="utf-8-sig"))
    check(isinstance(record, dict) and record.get("purpose") == "ios27-private-root-staging"
          and record.get("repository") == "MegaMind2566/ios-s10plus-exynos"
          and record.get("workspace_created_fresh") is True
          and record.get("owner_only_acl_verified") is True, "root_workspace_marker_refused")
    return workspace.resolve()


def checked_metadata(archive):
    infos = archive.infolist()
    check(len(infos) == ZIP_ENTRIES, "root_zip_directory_refused")
    result = {}
    for member in MEMBERS:
        matches = [item for item in infos if item.filename == member["member"]]
        check(len(matches) == 1, "root_zip_member_refused")
        info = matches[0]
        check(info.header_offset == member["header_offset"] and info.compress_type == zipfile.ZIP_STORED
              and info.flag_bits == 0 and info.file_size == member["bytes"]
              and info.compress_size == member["bytes"], "root_zip_member_refused")
        result[member["component"]] = info.CRC
    return result


def checked_local_offsets(reader):
    for member in MEMBERS:
        reader.seek(member["header_offset"])
        header = reader.read(30)
        check(len(header) == 30, "root_local_header_refused")
        values = struct.unpack("<4s5H3I2H", header)
        name_bytes, extra_bytes = values[-2:]
        check(values[0] == b"PK\x03\x04" and values[2] == 0 and values[3] == zipfile.ZIP_STORED
              and 0 < name_bytes <= 128 and extra_bytes <= 128
              and member["header_offset"]+30+name_bytes+extra_bytes == member["data_offset"],
              "root_local_header_refused")
        check(reader.read(name_bytes) == member["member"].encode("ascii"), "root_local_header_refused")


class StoredRanges:
    def __init__(self, components=None):
        selected = tuple(member["component"] for member in MEMBERS) if components is None else tuple(components)
        check(0 < len(selected) == len(set(selected))
              and set(selected) <= {member["component"] for member in MEMBERS}, "root_body_components_refused")
        self.members = tuple(dict(member) for member in MEMBERS if member["component"] in selected)
        self.byte_limit = sum(member["bytes"] for member in self.members)
        self.request_limit = sum((member["bytes"]+CHUNK-1)//CHUNK for member in self.members)
        self.requests = self.fetched = self.reserved = 0
        self.opener = input_probe.apple_opener()

    def read_range(self, offset, length):
        check(type(offset) is int and type(length) is int and 0 < length <= CHUNK
              and 0 <= offset <= input_probe.RESTORE_SIZE
              and length <= input_probe.RESTORE_SIZE-offset
              and any(member["data_offset"] <= offset < member["data_offset"]+member["bytes"]
                      and length <= member["data_offset"]+member["bytes"]-offset for member in self.members),
              "root_body_span_refused")
        check(self.requests < self.request_limit and self.reserved+length <= self.byte_limit,
              "root_body_budget_refused")
        self.requests += 1
        self.reserved += length
        request = urllib.request.Request(input_probe.IPSW_URL, headers={
            "Range": f"bytes={offset}-{offset+length-1}", "Accept-Encoding": "identity",
        })
        with self.opener.open(request, timeout=60) as response:
            check(response.status == 206 and response.geturl() == input_probe.IPSW_URL
                  and response.headers.get("Content-Range") ==
                  f"bytes {offset}-{offset+length-1}/{input_probe.RESTORE_SIZE}"
                  and response.headers.get("Content-Encoding", "identity") == "identity",
                  "root_body_response_refused")
            data = response.read(length+1)
        check(len(data) == length, "root_body_length_refused")
        self.fetched += length
        return data


def disk_digest(path):
    digest, count = hashlib.sha384(), 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK), b""):
            digest.update(chunk)
            count += len(chunk)
    return count, digest.hexdigest()


def _receive_stored(member, expected_crc, fetch, output, observed=None):
    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{1,63}", member["member"])
          and ".." not in member["member"], "root_output_name_refused")
    partial, accepted = output / (member["member"]+".partial"), output / member["member"]
    check(not partial.exists() and not partial.is_symlink() and not accepted.exists()
          and not accepted.is_symlink(), "root_component_output_exists")
    digest, crc, count = hashlib.sha384(), 0, 0
    with partial.open("xb") as target:
        while count < member["bytes"]:
            length = min(CHUNK, member["bytes"]-count)
            chunk = fetch.read_range(member["data_offset"]+count, length)
            check(len(chunk) == length, "root_body_length_refused")
            check(target.write(chunk) == length, "root_component_write_refused")
            digest.update(chunk)
            crc = zlib.crc32(chunk, crc)
            count += length
            if observed is not None:
                observed.update(component=member["component"], bytes_received=count,
                                current_sha384=digest.hexdigest(), current_crc32=crc)
                if count % (128 << 20) == 0 or count == member["bytes"]:
                    (output / "progress.json").write_text(json.dumps(observed, sort_keys=True)+"\n")
    check(count == member["bytes"] and partial.stat().st_size == count, "root_component_size_refused")
    check(crc == expected_crc, "root_component_crc_mismatch")
    return partial, accepted, count, digest.hexdigest()


def acquire_stored(member, expected_crc, fetch, output, observed=None):
    """Raw-reference path only; AEA plaintext references need a separate verifier."""
    check(member.get("reference_domain", "raw") == "raw", "root_authenticated_plaintext_pipeline_required")
    partial, accepted, count, received_sha = _receive_stored(member, expected_crc, fetch, output, observed)
    check(received_sha == member["sha384"], "root_component_manifest_digest_mismatch")
    disk_bytes, disk_sha = disk_digest(partial)
    check(disk_bytes == count and disk_sha == member["sha384"], "root_component_readback_mismatch")
    os.link(partial, accepted)
    partial.unlink()
    return {"component": member["component"], "member": member["member"], "bytes": count,
            "sha384": disk_sha, "zip_crc_checked": True, "manifest_digest_matched": True,
            "independent_readback_matched": True, "decrypted": False}


def transfer_aea_ciphertext(member, expected_crc, fetch, output, observed=None):
    """Transport/readback evidence only: never accepts a filename or manifest."""
    check(member.get("reference_domain") in ("authenticated_plaintext", "aea_domain_unverified"),
          "root_aea_reference_domain_refused")
    partial, _, count, received_sha = _receive_stored(member, expected_crc, fetch, output, observed)
    disk_bytes, disk_sha = disk_digest(partial)
    check(disk_bytes == count and disk_sha == received_sha, "root_ciphertext_readback_mismatch")
    return {
        "status": "AWAITING_AUTHENTICATED_PLAINTEXT_REFERENCE",
        "component": member["component"], "member": member["member"], "ciphertext_bytes": count,
        "ciphertext_sha384_observed": disk_sha, "zip_crc_checked": True,
        "ciphertext_readback_matched": True, "manifest_digest_matched": False,
        "accepted_filename_created": False, "decrypted": False,
    }


def copy_appos(output):
    source = ROOT / "out/experiments/ios27-appos-input-01/AppOS.dmg"
    check(source.is_file() and not source.is_symlink() and source.stat().st_size == appos.MEMBER_BYTES,
          "verified_local_appos_missing")
    partial, accepted = output / (appos.MEMBER+".partial"), output / appos.MEMBER
    check(not partial.exists() and not partial.is_symlink() and not accepted.exists()
          and not accepted.is_symlink(), "root_component_output_exists")
    copied = 0
    with source.open("rb") as incoming, partial.open("xb") as target:
        while chunk := incoming.read(min(CHUNK, appos.MEMBER_BYTES-copied+1)):
            check(copied+len(chunk) <= appos.MEMBER_BYTES, "local_appos_copy_size_mismatch")
            check(target.write(chunk) == len(chunk), "root_component_write_refused")
            copied += len(chunk)
    count, digest = disk_digest(partial)
    check(count == appos.MEMBER_BYTES and digest == appos.MEMBER_SHA384, "local_appos_copy_digest_mismatch")
    os.link(partial, accepted)
    partial.unlink()
    return {"component": "AppOS", "member": appos.MEMBER, "bytes": count, "sha384": digest,
            "manifest_digest_matched": True, "independent_readback_matched": True, "network_requests": 0}


def collect(workspace, batch="inputs-01"):
    workspace = checked_workspace(workspace)
    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", batch), "root_batch_name_refused")
    output = workspace / batch
    if output.exists() or output.is_symlink():
        return {"status": "FAILED", "error": "root_output_exists"}
    if any(member.get("reference_domain", "raw") != "raw" for member in MEMBERS):
        return {"status": "FAILED", "error": "root_authenticated_plaintext_pipeline_required"}
    required = sum(member["bytes"] for member in MEMBERS)+appos.MEMBER_BYTES+(128 << 20)
    check(shutil.disk_usage(workspace).free >= required, "root_input_disk_space_refused")
    output.mkdir(mode=0o700)
    report = {
        "status": "RUNNING", "scope": "local-private-fixed-root-input-components-only",
        "manifest_sha256": appos.MANIFEST_SHA256, "product_version": "27.2", "product_build": "24B119",
        "product_type": "iPhone12,1", "board": "n104ap", "batch": batch, "components": [],
        "binary_exported": False, "full_ipsw_downloaded": False, "filesystem_mounted": False,
        "apple_code_executed": False, "populated_root_exists": False, "image_signatures_verified": False,
        "phone_access": False, "licence_clearance": "NOT_CLAIMED", "flash_clearance": "BLOCKED",
    }
    metadata, fetch, observed = appos.ArchiveRanges(), StoredRanges(), {}
    try:
        report["components"].append(copy_appos(output))
        with zipfile.ZipFile(metadata) as archive:
            crcs = checked_metadata(archive)
        checked_local_offsets(metadata)
        for member in MEMBERS:
            report["active_component"] = member["component"]
            (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
            report["components"].append(acquire_stored(member, crcs[member["component"]], fetch, output, observed))
        report["status"] = "FIXED_ROOT_INPUT_BYTES_VERIFIED"
    except input_probe.build.ProbeError as error:
        report["status"], report["error"] = "FAILED", str(error)
    except urllib.error.HTTPError as error:
        report.update(status="FAILED", error="root_input_http_error", http_status=error.code)
    except http.client.HTTPException:
        report.update(status="FAILED", error="root_input_http_protocol_error")
    except (OSError, ValueError, zipfile.BadZipFile):
        report.update(status="FAILED", error="root_input_io_or_zip_error")
    finally:
        report.update(metadata_range_requests=metadata.requests, metadata_fetched_bytes=metadata.fetched,
                      body_range_requests=fetch.requests, body_fetched_bytes=fetch.fetched,
                      body_byte_budget=fetch.byte_limit, body_request_budget=fetch.request_limit)
        if observed:
            report["component_observation"] = observed
        metadata.close()
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    return report


def main(argv=None):
    parser = input_probe.build.Parser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--batch", default="inputs-01")
    try:
        args = parser.parse_args(argv)
        report = collect(args.workspace, args.batch)
    except input_probe.build.ProbeError as error:
        report = {"status": "FAILED", "error": str(error)}
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "root_workspace_io_error"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "FIXED_ROOT_INPUT_BYTES_VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
