"""Count conversion requirements in accepted numeric rows; never apply metadata."""
from collections import Counter

MAX_ROWS = 750_000
MAX_DISTINCT = 1_024
COLUMNS = (
    "component", "inode", "parent_inode", "private_id", "uid", "gid", "posix_mode",
    "bsd_flags", "apfs_internal_flags", "protection_class_raw", "nlink_or_children",
    "create_ns", "mod_ns", "change_ns", "access_ns", "uncompressed_size_raw",
    "write_generation", "xfield_type_bits", "xfield_flag_bits", "finder_info_hex",
    "finder_info_flags", "dstream_size_raw", "dstream_allocated_raw", "dstream_crypto_id_raw",
    "dstream_total_written_raw", "dstream_total_read_raw", "xattr_count", "stream_xattr_count",
    "compression_xattr_count", "resource_fork_count", "xattr_flag_bits", "record_type_bits",
)
HISTOGRAMS = (
    "bsd_flags", "apfs_internal_flags", "protection_class_raw", "xfield_type_bits",
    "xfield_flag_bits", "record_type_bits", "xattr_flag_bits",
)
TIMES = ("create_ns", "mod_ns", "change_ns", "access_ns")


class AuditError(ValueError):
    """Malformed or over-budget numeric input; messages never expose row data."""


def _bits(histogram, mask=(1 << 64) - 1):
    result = Counter()
    for value, count in histogram.items():
        value &= mask
        while value:
            bit = value & -value
            result[bit.bit_length() - 1] += count
            value ^= bit
    return sorted(map(list, result.items()))


def summarize(header, rows):
    if (not isinstance(header, dict) or header.get("schema") != "b2l-inode-stat-collection-v1"
            or header.get("columns") != list(COLUMNS)
            or any(header.get(key) is not False for key in
                   ("xattr_values_exported", "other_xfield_values_exported", "copy_fidelity_verified"))):
        raise AuditError("numeric_audit_header_refused")
    parts = header.get("parts")
    if (not isinstance(parts, list) or not 1 <= len(parts) <= 4
            or any(not isinstance(part, dict) or type(part.get("records")) is not int
                   or not 0 <= part["records"] <= MAX_ROWS for part in parts)):
        raise AuditError("numeric_audit_parts_refused")
    histograms = {name: Counter() for name in HISTOGRAMS}
    times = {name: {"zero_values": 0, "subsecond_values": 0, "outside_classic_hfs_seconds": 0,
                    "minimum_unix_seconds": None, "maximum_unix_seconds": None} for name in TIMES}
    totals = Counter()
    components, kinds, seen = Counter(), Counter(), set()
    widths = {name: 32 for name in ("uid", "gid", "bsd_flags", "protection_class_raw", "write_generation")}
    widths.update(posix_mode=16, xfield_flag_bits=8, finder_info_flags=8, xattr_flag_bits=16)
    for values in rows:
        if len(seen) == MAX_ROWS or not isinstance(values, list) or len(values) != len(COLUMNS):
            raise AuditError("numeric_audit_row_budget_or_shape_refused")
        row = dict(zip(COLUMNS, values))
        if row["component"] not in ("OS", "SystemOS", "AppOS"):
            raise AuditError("numeric_audit_component_refused")
        for name, value in row.items():
            if name in ("component", "finder_info_hex"):
                continue
            if type(value) is not int or not 0 <= value < 1 << widths.get(name, 64):
                raise AuditError("numeric_audit_integer_refused")
        identity = row["component"], row["inode"]
        kind = row["posix_mode"] & 0o170000
        if (not 0 < row["inode"] < 1 << 60 or identity in seen or kind not in (0o040000, 0o100000, 0o120000)
                or not 0 <= row["xattr_count"] <= 64
                or row["stream_xattr_count"] > row["xattr_count"]
                or row["compression_xattr_count"] > 1 or row["resource_fork_count"] > 1
                or row["compression_xattr_count"] + row["resource_fork_count"] > row["xattr_count"]):
            raise AuditError("numeric_audit_identity_kind_or_counts_refused")
        finder = row["finder_info_hex"]
        if (not isinstance(finder, str) or (finder and
                (len(finder) != 64 or any(c not in "0123456789abcdef" for c in finder)))):
            raise AuditError("numeric_audit_finderinfo_refused")
        seen.add(identity)
        components[row["component"]] += 1
        kinds[kind] += 1
        totals["xattr_bearing_inodes"] += bool(row["xattr_count"])
        totals["xattrs_observed"] += row["xattr_count"]
        totals["stream_xattrs_observed"] += row["stream_xattr_count"]
        totals["compression_xattrs_observed"] += row["compression_xattr_count"]
        totals["resource_forks_observed"] += row["resource_fork_count"]
        totals["finder_info_records"] += bool(finder)
        for name, histogram in histograms.items():
            histogram[row[name]] += 1
            if len(histogram) > MAX_DISTINCT:
                raise AuditError("numeric_audit_histogram_budget_refused")
        for name, observation in times.items():
            value = row[name]
            seconds, fraction = divmod(value, 1_000_000_000)
            observation["zero_values"] += value == 0
            observation["subsecond_values"] += fraction != 0
            observation["outside_classic_hfs_seconds"] += seconds + 2_082_844_800 > (1 << 32) - 1
            minimum, maximum = observation["minimum_unix_seconds"], observation["maximum_unix_seconds"]
            observation["minimum_unix_seconds"] = seconds if minimum is None else min(minimum, seconds)
            observation["maximum_unix_seconds"] = seconds if maximum is None else max(maximum, seconds)
    if not seen or len(seen) != sum(part["records"] for part in parts):
        raise AuditError("numeric_audit_part_count_mismatch")
    return {
        "status": "NUMERIC_CONVERSION_REQUIREMENTS_OBSERVED_NO_POLICY_ACCEPTANCE",
        "records": len(seen), "component_records": dict(components), "posix_kind_counts": sorted(map(list, kinds.items())),
        **totals, "histograms": {name: sorted(map(list, counts.items())) for name, counts in histograms.items()},
        "set_bit_frequencies": {name: _bits(counts) for name, counts in histograms.items()
                                if name != "protection_class_raw"},
        "bsd_flags_outside_hfs_storage_bits": _bits(histograms["bsd_flags"], ~0x00FF00FF),
        "time_observations": times, "conversion_policy_accepted": False, "copy_fidelity_verified": False,
        "metadata_applied": False, "phone_access": False, "flash_clearance": "BLOCKED",
    }
