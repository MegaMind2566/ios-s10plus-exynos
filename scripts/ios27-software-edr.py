#!/usr/bin/env python3
"""Derive the two same-length backboardd configurations for CPU-only scanout."""
import importlib.util
from pathlib import Path
import plistlib


SPEC = importlib.util.spec_from_file_location(
    "software_edr_bootstrap", Path(__file__).with_name("ios27-bootstrap-cache.py")
)
bootstrap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bootstrap)

JOB_PATH = "/System/Library/LaunchDaemons/com.apple.backboardd.plist"
LABEL = "com.apple.backboardd"
SERVICE = "com.apple.libEDR.Notification"


class EdrConfigError(ValueError):
    pass


def derive(job_data, cache_data):
    """Remove only the proven EDR advertisement; keep both file extents fixed."""
    if not isinstance(job_data, bytes) or not 0 < len(job_data) <= 64 << 10:
        raise EdrConfigError("backboardd_plist_bounds_refused")
    if not isinstance(cache_data, bytes):
        raise EdrConfigError("launch_cache_type_refused")

    job_format = plistlib.FMT_BINARY if job_data.startswith(b"bplist00") else plistlib.FMT_XML
    try:
        original_contract = bootstrap.contracts.inspect_launch_cache(cache_data)
        original_cache = plistlib.loads(cache_data, fmt=plistlib.FMT_BINARY)
        physical_job = plistlib.loads(job_data, fmt=job_format)
    except (ValueError, TypeError, RecursionError, OverflowError) as error:
        raise EdrConfigError("original_edr_configuration_refused") from error

    daemons = original_cache["LaunchDaemons"]
    cached_job = daemons.get(JOB_PATH)
    if (not isinstance(physical_job, dict) or not isinstance(cached_job, dict)
            or physical_job.get("Label") != LABEL
            or plistlib.dumps(cached_job, fmt=plistlib.FMT_BINARY)
            != plistlib.dumps(physical_job, fmt=plistlib.FMT_BINARY)):
        raise EdrConfigError("physical_and_cached_backboardd_jobs_differ")
    services = physical_job.get("MachServices")
    if (not isinstance(services, dict) or services.get(SERVICE) is not True
            or cached_job["MachServices"].get(SERVICE) is not True):
        raise EdrConfigError("exact_edr_advertisement_required")

    owners = []
    for jobs in (daemons, original_cache.get("LaunchAgents", {})):
        for path, job in jobs.items():
            declared = job.get("MachServices")
            if isinstance(declared, dict) and SERVICE in declared:
                owners.append((path, job.get("Label")))
    if owners != [(JOB_PATH, LABEL)]:
        raise EdrConfigError("edr_endpoint_owner_ambiguous")

    new_services = services.copy()
    del new_services[SERVICE]
    new_job = {**physical_job, "MachServices": new_services}
    new_cache = {**original_cache, "LaunchDaemons": {**daemons, JOB_PATH: new_job}}
    try:
        encoded_job = plistlib.dumps(new_job, fmt=job_format, sort_keys=True)
        if len(encoded_job) > len(job_data):
            raise EdrConfigError("new_backboardd_plist_does_not_fit")
        if job_format == plistlib.FMT_BINARY:
            encoded_job = bootstrap._pad(encoded_job, len(job_data))
        else:
            encoded_job += b" " * (len(job_data) - len(encoded_job))
        encoded_cache = bootstrap._pad(
            plistlib.dumps(new_cache, fmt=plistlib.FMT_BINARY, sort_keys=True), len(cache_data)
        )
        new_contract = bootstrap.contracts.inspect_launch_cache(encoded_cache)
        if (new_contract["daemon_count"] != original_contract["daemon_count"]
                or plistlib.loads(encoded_job, fmt=job_format) != new_job
                or plistlib.loads(encoded_cache, fmt=plistlib.FMT_BINARY) != new_cache):
            raise EdrConfigError("edr_configuration_roundtrip_refused")
    except bootstrap.BootstrapCacheError as error:
        raise EdrConfigError("new_edr_configuration_does_not_fit") from error
    return encoded_job, encoded_cache
