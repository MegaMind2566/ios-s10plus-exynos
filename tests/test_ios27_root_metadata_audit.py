"""Original numeric-demand controls; no firmware or filesystem conversion."""
import copy
import importlib.util
from pathlib import Path
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("metadata_audit", ROOT / "scripts/ios27-root-metadata-audit.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


def header(count=1):
    return {"schema": "b2l-inode-stat-collection-v1", "columns": list(audit.COLUMNS),
            "xattr_values_exported": False, "other_xfield_values_exported": False,
            "copy_fidelity_verified": False, "parts": [{"records": count}]}


def row(inode=19):
    data = {name: 0 for name in audit.COLUMNS}
    data.update(component="OS", inode=inode, posix_mode=0o100755, finder_info_hex="",
                bsd_flags=0x80000020, apfs_internal_flags=1 << 63, protection_class_raw=3,
                xfield_type_bits=(1 << 4) | (1 << 8), xattr_count=2, stream_xattr_count=1,
                compression_xattr_count=1, resource_fork_count=1, nlink_or_children=1,
                create_ns=(1 << 60) + 123, change_ns=3_000_000_000_000_000_000)
    return [data[name] for name in audit.COLUMNS]


class MetadataAuditTests(unittest.TestCase):
    def test_exact_time_and_raw_semantics_are_observed_not_converted(self):
        result = audit.summarize(header(), iter([row()]))
        self.assertEqual(result["records"], 1)
        self.assertEqual(result["xattrs_observed"], 2)
        self.assertEqual(result["stream_xattrs_observed"], 1)
        self.assertEqual(result["histograms"]["bsd_flags"], [[0x80000020, 1]])
        self.assertEqual(result["bsd_flags_outside_hfs_storage_bits"], [[31, 1]])
        self.assertEqual(result["time_observations"]["create_ns"]["subsecond_values"], 1)
        self.assertEqual(result["time_observations"]["create_ns"]["maximum_unix_seconds"],
                         ((1 << 60) + 123) // 1_000_000_000)
        self.assertEqual(result["time_observations"]["change_ns"]["outside_classic_hfs_seconds"], 1)
        self.assertFalse(result["conversion_policy_accepted"])
        self.assertFalse(result["copy_fidelity_verified"])
        self.assertNotIn("inode", result)

    def test_duplicate_identity_and_inconsistent_counts_refuse(self):
        with self.assertRaises(audit.AuditError):
            audit.summarize(header(2), [row(), row()])
        for field, value in (("xattr_count", 1), ("stream_xattr_count", 3),
                             ("compression_xattr_count", 3), ("resource_fork_count", 3),
                             ("posix_mode", 0o020000), ("xattr_count", 65)):
            data = row()
            data[audit.COLUMNS.index(field)] = value
            with self.subTest(field=field, value=value), self.assertRaises(audit.AuditError):
                audit.summarize(header(), [data])

    def test_boolean_float_width_and_malformed_finderinfo_refuse(self):
        for field, value in (("inode", True), ("create_ns", float(1 << 60)),
                             ("create_ns", 1 << 64), ("uid", 1 << 32),
                             ("posix_mode", 1 << 16), ("component", "foreign"),
                             ("finder_info_hex", "ff"), ("finder_info_hex", "z" * 64)):
            data = row()
            data[audit.COLUMNS.index(field)] = value
            with self.subTest(field=field), self.assertRaises(audit.AuditError):
                audit.summarize(header(), [data])

    def test_header_shape_and_part_count_remain_bound(self):
        for change in ({"schema": "unknown"}, {"copy_fidelity_verified": True},
                       {"parts": [{"records": 2}]}, {"columns": ["inode"] * 32}):
            data = copy.deepcopy(header())
            data.update(change)
            with self.subTest(change=change), self.assertRaises(audit.AuditError):
                audit.summarize(data, [row()])

    def test_row_and_histogram_budgets_are_enforced_at_next_value(self):
        with mock.patch.object(audit, "MAX_ROWS", 2):
            self.assertEqual(audit.summarize(header(2), [row(1), row(2)])["records"], 2)
            with self.assertRaisesRegex(audit.AuditError, "numeric_audit_row_budget_or_shape_refused"):
                audit.summarize(header(2), [row(1), row(2), row(3)])
        different = row(2)
        different[audit.COLUMNS.index("protection_class_raw")] = 4
        with mock.patch.object(audit, "MAX_DISTINCT", 1):
            with self.assertRaises(audit.AuditError):
                audit.summarize(header(2), [row(), different])
