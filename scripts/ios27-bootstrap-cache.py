#!/usr/bin/env python3
"""Derive only an opt-in diagnostic launch job; no HFS/host writes or migration."""
import hashlib
import importlib.util
from pathlib import Path
import plistlib
import re
import struct

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bootstrap_contracts", ROOT / "scripts/ios27-loader-contracts.py")
contracts = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contracts)
DIAGNOSTIC_PATH = "/usr/local/libexec/b2l-ios27-runtime-diagnostic"
JOB_PATH = "/System/Library/LaunchDaemons/dev.b2l.ios27-runtime-diagnostic.plist"
CACHE_PATH = "/private/var/db/b2l-ios27-launchd-cache.plist"


class BootstrapCacheError(ValueError):
    pass


def _pad(encoded, expected_bytes):
    if not len(encoded) <= expected_bytes <= 4 << 20:
        raise BootstrapCacheError("derived_cache_does_not_fit_original_handoff")
    # Keep object offsets unchanged; move the complete offset table and trailer.
    # The table's own absolute position is the trailer's last big-endian uint64.
    offset = struct.unpack_from(">Q", encoded, len(encoded)-8)[0]
    padding = expected_bytes-len(encoded)
    return encoded[:offset]+bytes(padding)+encoded[offset:-8]+struct.pack(">Q", offset+padding)


def derive_cache(source, expected_sha256):
    if (type(source) is not bytes or not 40 <= len(source) <= 4 << 20
            or type(expected_sha256) is not str or not re.fullmatch("[0-9a-f]{64}", expected_sha256)
            or hashlib.sha256(source).hexdigest() != expected_sha256):
        raise BootstrapCacheError("source_cache_identity_or_bounds_refused")
    try:
        source_contract = contracts.inspect_launch_cache(source)
        original = plistlib.loads(source, fmt=plistlib.FMT_BINARY)
        derived = plistlib.loads(source, fmt=plistlib.FMT_BINARY)
        if JOB_PATH in derived["LaunchDaemons"]:
            raise BootstrapCacheError("owned_diagnostic_job_already_present")
        log = "/private/var/log/b2l-ios27-runtime-diagnostic.log"
        job = {
            "Label": "dev.b2l.ios27-runtime-diagnostic",
            "ProgramArguments": [DIAGNOSTIC_PATH], "RunAtLoad": True, "KeepAlive": False,
            "UserName": "root", "ProcessType": "Background", "LowPriorityIO": True,
            "StandardOutPath": log, "StandardErrorPath": log,
        }
        derived["LaunchDaemons"][JOB_PATH] = job
        encoded = plistlib.dumps(derived, fmt=plistlib.FMT_BINARY, sort_keys=True, skipkeys=False)
        cache = _pad(encoded, len(source))
        derived_contract = contracts.inspect_launch_cache(cache)
        check = plistlib.loads(cache, fmt=plistlib.FMT_BINARY)
        installed = check["LaunchDaemons"].pop(JOB_PATH)
        if (check != original or installed != job or len(cache) != len(source)
                or derived_contract["daemon_count"] != source_contract["daemon_count"]+1):
            raise BootstrapCacheError("original_entries_or_owned_job_changed")
        job_data = plistlib.dumps(job, fmt=plistlib.FMT_XML, sort_keys=True, skipkeys=False)
    except contracts.ContractError as error:
        raise BootstrapCacheError(str(error)) from None
    except (ValueError, TypeError, OverflowError, RecursionError, KeyError) as error:
        if isinstance(error, BootstrapCacheError):
            raise
        raise BootstrapCacheError("cache_derivation_or_roundtrip_refused") from None
    return cache, job_data, {
        "source_cache_bytes": len(source), "source_cache_sha256": expected_sha256,
        "derived_cache_bytes": len(cache), "derived_cache_sha256": hashlib.sha256(cache).hexdigest(),
        "job_bytes": len(job_data), "job_sha256": hashlib.sha256(job_data).hexdigest(),
        "source_daemon_count": source_contract["daemon_count"],
        "derived_daemon_count": derived_contract["daemon_count"], "original_entries_preserved": True,
        "native_migration_invoked": False, "runtime": "NOT_RUN", "flash_clearance": "BLOCKED",
    }
