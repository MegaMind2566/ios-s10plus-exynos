"""Original complete-root interchange controls; no firmware or image writes."""
import copy
import hashlib
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_program", ROOT / "scripts/hfs-root-program.py")
program = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(program)


def stat(inode, kind=4, *, compressed=0, forks=0, attrs=0):
    return {"component": "OS", "inode": inode, "uid": 501, "gid": 20,
            "posix_mode": (kind << 12) | 0o750, "bsd_flags": compressed*32,
            "apfs_internal_flags": 278528 if forks else (294912 if compressed else 32768),
            "protection_class_raw": 0, "dstream_crypto_id_raw": 0,
            "finder_info_hex": "", "xfield_type_bits": 16,
            "create_ns": 1, "mod_ns": 1_000_000_002, "change_ns": 2_000_000_003,
            "access_ns": 3_000_000_004, "xattr_count": attrs,
            "compression_xattr_count": compressed, "resource_fork_count": forks}


def value(inode, blob, raw, *, name=None, offset=0):
    row = {"component": "OS", "inode": inode, "blob": blob, "offset": offset,
           "size_bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    if name is not None:
        row["name"] = name
    return row


class RootProgramTests(unittest.TestCase):
    def setUp(self):
        self.nodes = [
            {"path": "/", "component": "OS", "inode": 1, "kind": 4},
            {"path": "/A", "component": "OS", "inode": 11, "kind": 8, "size_bytes": 3},
            {"path": "/B", "component": "OS", "inode": 11, "kind": 8, "size_bytes": 3, "alias_of": "/A"},
            {"path": "/J", "component": "OS", "inode": 12, "kind": 10, "link_target": "A"},
        ]
        self.metadata = [stat(1), stat(11, 8, compressed=1, forks=1, attrs=2), stat(12, 10, attrs=1)]
        header = struct.pack("<IIQ", 0x636d7066, 4, 3)
        self.data = [value(11, 0, b"abc")]
        self.attrs = [value(11, 1, b"fork", name="com.apple.ResourceFork"),
                      value(11, 3, header, name="com.apple.decmpfs"),
                      value(12, 3, b"A\0", offset=16, name="com.apple.fs.symlink")]
        self.sizes = [3, 4, 0, 18, 0]

    def compile(self, **kwargs):
        inputs = dict(nodes=self.nodes, metadata=self.metadata, data=self.data,
                      attributes=self.attrs, blob_sizes=self.sizes, policy=program.POLICY)
        inputs.update(kwargs)
        return program.compile_program(**inputs)

    def test_complete_source_join_produces_independent_indices_and_inactive_representation(self):
        binary, report = self.compile()
        header = struct.unpack_from(">8s6I5Q", binary)
        self.assertEqual(header, (b"B2LHFS01", 80, 56, 4, 4, 7, 1, *self.sizes))
        nodes = [struct.unpack_from(">IIQBBH3I4I3IHH4I", binary, 72+80*i) for i in range(4)]
        self.assertEqual(nodes[1][1:5], (1, 11, 1, 8))
        self.assertEqual(nodes[2][1], 1)
        self.assertEqual(nodes[1][8], 32)  # Original flags remain explicit.
        self.assertEqual(nodes[1][13], 0)  # Decoded runtime representation.
        self.assertEqual(nodes[1][9:13], (2082844800, 2082844801, 2082844802, 2082844803))
        self.assertEqual(nodes[1][18:21], (0, 1, 2))
        self.assertEqual(report["native_hardlink_groups"], 1)
        self.assertEqual(report["compression_flag_conversions"], 1)
        self.assertEqual(binary[-7:], b"A\0B\0J\0A")
        self.assertFalse(report["populated_iOS_root_exists"])

    def test_inputs_are_unchanged(self):
        before = copy.deepcopy((self.nodes, self.metadata, self.data, self.attrs, self.sizes))
        self.compile()
        self.assertEqual(before, (self.nodes, self.metadata, self.data, self.attrs, self.sizes))

    def test_named_policy_required_and_no_unapproved_budget(self):
        for policy in (None, "", True, "lossless-runtime"):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                self.compile(policy=policy)
        for budget in (True, 0, 750001):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                self.compile(max_entries=budget)
        with self.assertRaises(ValueError):
            self.compile(max_entries=3)
        self.compile(max_entries=4)

    def test_unknown_flags_protection_crypto_finder_and_boolean_scalars_refuse(self):
        for field, value_ in (("bsd_flags", 64), ("protection_class_raw", 1),
                              ("dstream_crypto_id_raw", 1), ("finder_info_hex", "00"*32),
                              ("uid", True), ("posix_mode", 0), ("inode", 0)):
            records = copy.deepcopy(self.metadata)
            records[1][field] = value_
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.compile(metadata=records)

    def test_missing_extra_or_duplicate_sources_are_not_silently_discarded(self):
        cases = [
            {"metadata": self.metadata[:-1]}, {"metadata": self.metadata+[stat(99)]},
            {"metadata": self.metadata+[self.metadata[0]]},
            {"data": []}, {"data": self.data+[value(99, 0, b"")]},
            {"attributes": self.attrs[:-1]}, {"attributes": self.attrs+[self.attrs[0]]},
            {"attributes": self.attrs+[value(99, 3, b"x", name="other")]},
        ]
        for changes in cases:
            with self.subTest(keys=list(changes)), self.assertRaises(ValueError):
                self.compile(**changes)

    def test_wrong_range_blob_hash_overlap_gap_and_attribute_class_refuse(self):
        for field, value_ in (("blob", 0), ("name", "unknown"), ("offset", 1),
                              ("size_bytes", 536870913), ("sha256", "z"*64)):
            records = copy.deepcopy(self.attrs)
            records[0][field] = value_
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.compile(attributes=records)
        for sizes in ([3, 4, 0, 19, 0], [3, 4, 0, 17, 0], [True, 4, 0, 18, 0]):
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                self.compile(blob_sizes=sizes)

    def test_namespace_parent_kind_alias_and_non_ASCII_guards_remain(self):
        for field, value_ in (("path", "/missing/A"), ("path", "/é"),
                              ("kind", 4), ("size_bytes", 4), ("alias_of", "/J")):
            records = copy.deepcopy(self.nodes)
            records[2][field] = value_
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.compile(nodes=records)
        with self.assertRaises(ValueError):
            self.compile(nodes=self.nodes+[self.nodes[0]])

    def test_generated_Cryptexes_inherits_measured_parent_and_is_not_APFS(self):
        nodes = [self.nodes[0], {"path": "/private", "component": "OS", "inode": 2, "kind": 4},
                 {"path": "/private/preboot", "component": "OS", "inode": 3, "kind": 4},
                 {"path": "/private/preboot/Cryptexes", "component": None, "inode": 0,
                  "kind": 4, "metadata_required": True}]
        binary, report = self.compile(nodes=nodes, metadata=[stat(1), stat(2), stat(3)],
                                      data=[], attributes=[], blob_sizes=[0]*5)
        parent = struct.unpack_from(">IIQBBH3I4I3IHH4I", binary, 72+2*80)
        generated = struct.unpack_from(">IIQBBH3I4I3IHH4I", binary, 72+3*80)
        self.assertEqual(generated[2:5], (0, 0, 4))
        self.assertEqual(generated[5:14], parent[5:14])
        self.assertEqual(generated[-1], 1)
        self.assertEqual(report["generated_parent_metadata_inheritances"], 1)
        nodes[-1]["path"] = "/private/preboot/other"
        with self.assertRaises(ValueError):
            self.compile(nodes=nodes, metadata=[stat(1), stat(2), stat(3)],
                         data=[], attributes=[], blob_sizes=[0]*5)
