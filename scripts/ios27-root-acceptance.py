#!/usr/bin/env python3
"""Verify private AEA input/output identities against a local decoder receipt."""

import hashlib
import importlib.util
import os
from pathlib import Path
import zlib


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("acceptance_inputs", ROOT / "scripts/ios27-root-inputs.py")
inputs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(inputs)
check = inputs.check
DECODER_VERSION = "3.1.758"
DECODER_SOURCE = "b7c78d3da084aaab765a526bbda30dc6785eec20"
DECODER_SHA256 = "4a0c30a7c8124429d82a19e3a63277e6d0a5413607c67114d1bd2715f2a15268"
PLAINTEXT_LIMIT = 64 << 30


def contained_path(path, workspace):
    path = Path(path).absolute()
    check(path.is_relative_to(workspace) and path != workspace
          and path.resolve() == path and not path.is_symlink(), "root_private_path_refused")
    return path


def file_evidence(path, limit, plaintext=False):
    check(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit,
          "root_input_file_refused")
    digest, crc, count = hashlib.sha384(), 0, 0
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        prefix = stream.read(64)
        check(prefix[32:36] == b"NXSB" if plaintext else prefix[:4] == b"AEA1",
              "root_input_magic_refused")
        stream.seek(0)
        while chunk := stream.read(inputs.CHUNK):
            count += len(chunk)
            check(count <= limit, "root_input_file_refused")
            digest.update(chunk)
            crc = zlib.crc32(chunk, crc)
        after = os.fstat(stream.fileno())
    identity = lambda info: (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)
    check(identity(before) == identity(after) and count == before.st_size, "root_input_changed_during_read")
    return {"bytes": count, "sha384": digest.hexdigest(), "crc32": crc}


def accept_plaintext(member, ciphertext, plaintext, expected_crc, proof, output, workspace):
    """Local receipt is provenance, not a signature; rehash both actual files."""
    workspace = inputs.checked_workspace(workspace)
    ciphertext, plaintext, output = (contained_path(path, workspace)
                                     for path in (ciphertext, plaintext, output))
    check(output.is_dir() and member["component"] in ("OS", "SystemOS")
          and member.get("reference_domain") in ("authenticated_plaintext", "aea_domain_unverified"),
          "root_plaintext_acceptance_refused")
    accepted = output / (member["component"]+".dmg")
    check(not accepted.exists() and not accepted.is_symlink(), "root_component_output_exists")
    check(isinstance(proof, dict) and proof.get("decoder_version") == DECODER_VERSION
          and proof.get("decoder_source") == DECODER_SOURCE
          and proof.get("decoder_executable_sha256") == DECODER_SHA256
          and type(proof.get("decoder_exit_status")) is int and proof["decoder_exit_status"] == 0
          and proof.get("explicit_private_PEM_used") is True
          and proof.get("embedded_or_online_key_fallback_used") is False,
          "root_authenticated_decoder_receipt_refused")
    cipher = file_evidence(ciphertext, member["bytes"])
    check(cipher["bytes"] == member["bytes"] and cipher["crc32"] == expected_crc
          and cipher["sha384"] == proof.get("ciphertext_sha384"), "root_ciphertext_provenance_mismatch")
    plain = file_evidence(plaintext, PLAINTEXT_LIMIT, plaintext=True)
    check(plain["bytes"] == proof.get("plaintext_bytes")
          and plain["sha384"] == proof.get("plaintext_sha384")
          and plain["sha384"] == member["sha384"], "root_plaintext_manifest_digest_mismatch")
    os.link(plaintext, accepted)
    return {
        "status": "AUTHENTICATED_PLAINTEXT_REFERENCE_VERIFIED", "component": member["component"],
        "bytes": plain["bytes"], "sha384": plain["sha384"], "reference_domain": "authenticated_plaintext",
        "manifest_digest_matched": True, "independent_readback_matched": True,
        "ciphertext_bytes": cipher["bytes"], "ciphertext_crc32": cipher["crc32"],
        "ciphertext_sha384_observed": cipher["sha384"], "input_files_preserved": True,
        "decoder_executable_sha256": DECODER_SHA256, "decoder_receipt_bound_to_input_output": True,
        "image_signatures_verified": False, "filesystem_mounted": False,
        "populated_root_exists": False, "phone_access": False, "flash_clearance": "BLOCKED",
    }


def verify_input_set(directory, receipts, workspace):
    """Rehash all three accepted files; this is input integrity, not a root."""
    workspace = inputs.checked_workspace(workspace)
    directory = contained_path(directory, workspace)
    check(directory.is_dir() and isinstance(receipts, dict)
          and set(receipts) == {"OS", "SystemOS", "AppOS"}, "root_input_set_incomplete")
    expected = [(member["component"], member["component"]+".dmg", member["sha384"], PLAINTEXT_LIMIT)
                for member in inputs.MEMBERS]
    expected.append(("AppOS", inputs.appos.MEMBER, inputs.appos.MEMBER_SHA384, inputs.appos.MEMBER_BYTES))
    components = []
    for component, filename, reference, limit in expected:
        receipt = receipts[component]
        check(isinstance(receipt, dict) and receipt.get("component") == component
              and receipt.get("manifest_digest_matched") is True
              and receipt.get("independent_readback_matched") is True, "root_input_set_receipt_refused")
        if component != "AppOS":
            check(receipt.get("status") == "AUTHENTICATED_PLAINTEXT_REFERENCE_VERIFIED"
                  and receipt.get("decoder_executable_sha256") == DECODER_SHA256
                  and receipt.get("decoder_receipt_bound_to_input_output") is True,
                  "root_input_set_aea_receipt_refused")
        path = contained_path(directory / filename, workspace)
        actual = file_evidence(path, limit, plaintext=True)
        check(actual["bytes"] == receipt.get("bytes")
              and actual["sha384"] == reference == receipt.get("sha384"), "root_input_set_readback_mismatch")
        components.append({"component": component, "file": filename, "bytes": actual["bytes"],
                           "sha384": actual["sha384"], "independent_readback_matched": True})
    return {
        "status": "FIXED_ROOT_PLAINTEXT_INPUTS_VERIFIED", "components": components,
        "manifest_sha256": inputs.appos.MANIFEST_SHA256, "product_version": "27.2", "product_build": "24B119",
        "product_type": "iPhone12,1", "board": "n104ap", "image_signatures_verified": False,
        "filesystem_mounted": False, "populated_root_exists": False, "phone_access": False,
        "flash_clearance": "BLOCKED",
    }
