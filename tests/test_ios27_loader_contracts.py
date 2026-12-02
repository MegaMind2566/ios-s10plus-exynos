"""Original metadata fixtures, not runnable Apple Mach-O files or launch caches."""

import contextlib
import importlib.util
import hashlib
import io
import json
from pathlib import Path
import plistlib
import struct
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ios27_contracts", ROOT / "scripts/ios27-loader-contracts.py")
contracts = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contracts)


def string_command(kind, value, header_bytes=12):
    payload = value.encode() + b"\0"
    size = (header_bytes + len(payload) + 7) & ~7
    header = struct.pack("<3I", kind, size, header_bytes) + bytes(header_bytes - 12)
    return header + payload + bytes(size - header_bytes - len(payload))


def macho_fixture(kind=2):
    def segment(name, vm, offset, length, protection):
        return struct.pack("<2I16s4Q4I", 0x19, 72, name, vm, 4096,
                           offset, length, protection, protection, 0, 0)
    commands = [
        segment(b"__TEXT", 0x100000000, 0, 1536, 5),
        segment(b"__LINKEDIT", 0x100001000, 1536, 512, 1),
        struct.pack("<6I", 0x32, 24, 2, 0x1B0200, 0x1B0200, 0),
        string_command(0xE if kind == 2 else 0xF, "/usr/lib/dyld"),
        struct.pack("<4I", 0x1D, 16, 1792, 256),
        struct.pack("<4I", 0x80000034, 16, 1536, 64),
    ]
    if kind == 2:
        commands += [struct.pack("<2I2Q", 0x80000028, 24, 1024, 0),
                     string_command(0xC, "/usr/lib/libSystem.B.dylib", 24)]
    data = bytearray(2048)
    struct.pack_into("<8I", data, 0, 0xFEEDFACF, 0x100000C, 0x80000002,
                     kind, len(commands), sum(map(len, commands)), 0, 0)
    payload = b"".join(commands)
    data[32:32+len(payload)] = payload
    return bytes(data)


def command_offset(data, wanted):
    at = 32
    for _ in range(struct.unpack_from("<I", data, 16)[0]):
        kind, size = struct.unpack_from("<2I", data, at)
        if kind == wanted:
            return at
        at += size
    raise AssertionError("Fixture command missing")


class MachoContractTests(unittest.TestCase):
    def test_launchd_reports_bounded_loading_contract_not_execution_or_signature_trust(self):
        report = contracts.inspect_macho(macho_fixture(), "launchd")
        self.assertEqual(report["cpu_subtype"], "ARM64E")
        self.assertEqual(report["segment_count"], 2)
        self.assertEqual(report["minimum_os"], "27.2.0")
        self.assertEqual(report["platform"], 2)
        self.assertTrue(report["loads_expected_dyld"])
        self.assertTrue(report["links_libSystem"])
        self.assertTrue(report["chained_fixups_present"])
        self.assertEqual(report["code_signature_bytes"], 256)
        self.assertEqual(report["execution"], "NOT_RUN")
        self.assertFalse(report["signature_verified"])
        self.assertEqual(report["abi_compatibility"], "NOT_CHECKED")

    def test_dyld_requires_its_own_file_type(self):
        self.assertEqual(contracts.inspect_macho(macho_fixture(7), "dyld")["file_type"], 7)
        with self.assertRaisesRegex(contracts.ContractError, "macho_header_invalid"):
            contracts.inspect_macho(macho_fixture(), "dyld")

    def test_wrong_cpu_subtype_magic_or_incomplete_header_refuses(self):
        for offset, value in ((0, 0), (4, 7), (8, 1)):
            data = bytearray(macho_fixture())
            struct.pack_into("<I", data, offset, value)
            with self.assertRaises(contracts.ContractError):
                contracts.inspect_macho(bytes(data), "launchd")
        with self.assertRaises(contracts.ContractError):
            contracts.inspect_macho(b"short", "launchd")

    def test_command_sizes_must_be_aligned_bounded_and_exhaust_exact_table(self):
        for offset, value in ((20, 2**32-1), (36, 7), (36, 73), (16, 1)):
            data = bytearray(macho_fixture())
            struct.pack_into("<I", data, offset, value)
            with self.subTest(offset=offset, value=value), self.assertRaises(contracts.ContractError):
                contracts.inspect_macho(bytes(data), "launchd")

    def test_segment_and_linkedit_ranges_must_fit_the_actual_file(self):
        for offset, value, fmt in ((32+40, 2048, "<Q"), (32+24, 2**64-4096, "<Q"),
                                   (command_offset(macho_fixture(), 0x1D)+12, 257, "<I")):
            data = bytearray(macho_fixture())
            struct.pack_into(fmt, data, offset, value)
            with self.subTest(offset=offset), self.assertRaisesRegex(
                    contracts.ContractError, r"macho_(segment|linkedit)_invalid"):
                contracts.inspect_macho(bytes(data), "launchd")

    def test_entry_must_land_in_file_backed_executable_segment(self):
        data = bytearray(macho_fixture())
        struct.pack_into("<Q", data, command_offset(data, 0x80000028)+8, 1600)
        with self.assertRaisesRegex(contracts.ContractError, "macho_entry_invalid"):
            contracts.inspect_macho(bytes(data), "launchd")

    def test_dylinker_and_build_platform_are_exact_not_arbitrary_strings(self):
        for mutate in ("path", "platform"):
            data = bytearray(macho_fixture())
            if mutate == "path":
                at = command_offset(data, 0xE) + 12
                data[at] = ord("X")
            else:
                struct.pack_into("<I", data, command_offset(data, 0x32)+8, 7)
            with self.assertRaises(contracts.ContractError):
                contracts.inspect_macho(bytes(data), "launchd")

    def test_overlapping_segments_duplicate_commands_and_unterminated_strings_refuse(self):
        for mutation in ("overlap", "duplicate", "unterminated"):
            data = bytearray(macho_fixture())
            if mutation == "overlap":
                struct.pack_into("<Q", data, 32+72+24, 0x100000800)
            elif mutation == "duplicate":
                struct.pack_into("<I", data, command_offset(data, 0x80000034), 0x1D)
            else:
                at = command_offset(data, 0xE)
                size = struct.unpack_from("<I", data, at+4)[0]
                data[at+12:at+size] = b"X" * (size-12)
            with self.subTest(mutation=mutation), self.assertRaises(contracts.ContractError):
                contracts.inspect_macho(bytes(data), "launchd")


def cache_fixture():
    return {
        "LaunchDaemons": {
            "/System/Library/LaunchDaemons/com.example.fixture.plist": {
                "Label": "com.example.fixture", "ProgramArguments": ["/fixture/not-a-program"],
            },
        },
        "LaunchAgents": {},
    }


def cache_with_object_count(count):
    source = cache_fixture()
    source["fixture_values"] = []
    initial = plistlib.dumps(source, fmt=plistlib.FMT_BINARY)
    overhead = struct.unpack_from(">Q", initial, len(initial)-24)[0]
    source["fixture_values"] = list(range(count-overhead))
    data = plistlib.dumps(source, fmt=plistlib.FMT_BINARY)
    assert struct.unpack_from(">Q", data, len(data)-24)[0] == count
    return data


class LaunchCacheContractTests(unittest.TestCase):
    def test_only_bounded_source_counts_and_hash_are_reported(self):
        data = plistlib.dumps(cache_fixture(), fmt=plistlib.FMT_BINARY)
        report = contracts.inspect_launch_cache(data)
        self.assertEqual(report["daemon_count"], 1)
        self.assertEqual(report["agent_count"], 0)
        self.assertEqual(report["bytes"], len(data))
        self.assertEqual(len(report["sha256"]), 64)
        self.assertNotIn("com.example.fixture", str(report))
        self.assertFalse(report["modified"])
        self.assertFalse(report["signature_verified"])
        self.assertEqual(report["handoff_compatibility"], "NOT_CHECKED")

    def test_xml_truncated_or_oversized_object_table_refuses(self):
        valid = plistlib.dumps(cache_fixture(), fmt=plistlib.FMT_BINARY)
        bad_count = bytearray(valid)
        struct.pack_into(">Q", bad_count, len(bad_count)-24, 2**64-1)
        for data in (b"", valid[:-1], bytes(bad_count), plistlib.dumps(cache_fixture())):
            with self.assertRaises(contracts.ContractError):
                contracts.inspect_launch_cache(data)

    def test_table_refusal_retains_numeric_observations_without_cache_payload(self):
        data = bytearray(plistlib.dumps(cache_fixture(), fmt=plistlib.FMT_BINARY))
        struct.pack_into(">Q", data, len(data)-24, 50001)
        with self.assertRaisesRegex(contracts.ContractError, "launch_cache_table_invalid") as caught:
            contracts.inspect_launch_cache(bytes(data))
        observed = caught.exception.observations
        self.assertEqual(observed["object_count"], 50001)
        self.assertEqual(observed["file_bytes"], len(data))
        self.assertTrue(observed["object_count_within_ceiling"])
        self.assertFalse(observed["entries_fit_before_trailer"])
        self.assertTrue(all(isinstance(value, (int, bool)) for value in observed.values()))
        self.assertNotIn("com.example.fixture", str(observed))

    def test_valid_binary_plist_with_actual_input_object_count_is_accepted(self):
        data = cache_with_object_count(86930)
        before = hashlib.sha256(data).hexdigest()
        report = contracts.inspect_launch_cache(data)
        self.assertEqual(report["declared_object_count"], 86930)
        self.assertEqual(report["daemon_count"], 1)
        self.assertEqual(report["sha256"], before)
        self.assertEqual(hashlib.sha256(data).hexdigest(), before)
        self.assertFalse(report["modified"])

    def test_exact_new_object_boundary_passes_and_next_object_refuses_before_parsing(self):
        self.assertEqual(contracts.inspect_launch_cache(cache_with_object_count(100000))[
            "declared_object_count"], 100000)
        data = cache_with_object_count(100001)
        with patch.object(contracts.plistlib, "loads") as parse:
            with self.assertRaisesRegex(contracts.ContractError, "launch_cache_table_invalid") as caught:
                contracts.inspect_launch_cache(data)
        parse.assert_not_called()
        self.assertFalse(caught.exception.observations["object_count_within_ceiling"])
        self.assertTrue(caught.exception.observations["entries_fit_before_trailer"])

    def test_larger_object_budget_does_not_raise_traversal_limit(self):
        source = cache_fixture()
        source["fixture_values"] = [None] * 100001
        data = plistlib.dumps(source, fmt=plistlib.FMT_BINARY)
        self.assertLess(struct.unpack_from(">Q", data, len(data)-24)[0], 50000)
        with self.assertRaisesRegex(contracts.ContractError, "launch_cache_structure_invalid"):
            contracts.inspect_launch_cache(data)

    def test_daemon_dictionary_is_required_not_an_invented_empty_cache(self):
        for source in ({}, {"LaunchDaemons": []}, {"LaunchDaemons": {}},
                       {"LaunchDaemons": {"fixture": "not a job"}}):
            with self.assertRaises(contracts.ContractError):
                contracts.inspect_launch_cache(plistlib.dumps(source, fmt=plistlib.FMT_BINARY))

    def test_preexisting_owned_bootstrap_job_refuses(self):
        source = cache_fixture()
        source["LaunchDaemons"]["/System/Library/LaunchDaemons/dev.b2l.system-app-bootstrap-v2.plist"] = {}
        with self.assertRaisesRegex(contracts.ContractError, "launch_cache_owned_job_present"):
            contracts.inspect_launch_cache(plistlib.dumps(source, fmt=plistlib.FMT_BINARY))

    def test_excessive_nesting_never_becomes_a_compatible_source(self):
        source = cache_fixture()
        value = []
        for _ in range(40):
            value = [value]
        source["fixture"] = value
        with self.assertRaisesRegex(contracts.ContractError, "launch_cache_structure_invalid"):
            contracts.inspect_launch_cache(plistlib.dumps(source, fmt=plistlib.FMT_BINARY))


class LoaderProbeIntegrationTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("contract_probe", ROOT / "scripts/ios27-input-probe.py")
        self.probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.probe)
        scratch = ROOT / "out/ios27-loader-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)
        self.files = {
            "System/Library/CoreServices/SystemVersion.plist": plistlib.dumps({
                "ProductVersion": "27.2", "ProductBuildVersion": "24B119",
            }),
            "sbin/launchd": macho_fixture(),
            "usr/lib/dyld": macho_fixture(7),
            "System/Library/xpc/launchd.plist": plistlib.dumps(cache_fixture(), fmt=plistlib.FMT_BINARY),
        }
        for name, data in self.files.items():
            path = self.output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.hashes = dict(zip(("system_version_sha256", "launchd_sha256"),
                               (hashlib.sha256(data).hexdigest() for data in list(self.files.values())[:2])))

    def test_real_inspection_path_combines_contracts_without_exporting_jobs(self):
        with patch.object(self.probe, "REFERENCE_IDENTITY_HASHES", self.hashes):
            report = self.probe.inspect_files(self.output, loader_contracts=True)
        self.assertEqual(report["loader_contracts"]["dyld"]["file_type"], 7)
        self.assertEqual(report["loader_contracts"]["launch_cache"]["daemon_count"], 1)
        self.assertEqual(report["launchd_sha256"], report["loader_contracts"]["launchd"]["sha256"])
        self.assertNotIn("com.example.fixture", str(report))

    def test_same_version_but_other_reference_bytes_refuse(self):
        with self.assertRaisesRegex(self.probe.build.ProbeError, "ios27_reference_digest_mismatch"):
            self.probe.inspect_files(self.output, loader_contracts=True)

    def test_missing_dyld_does_not_invent_a_loading_result(self):
        (self.output / "usr/lib/dyld").unlink()
        with self.assertRaisesRegex(self.probe.build.ProbeError, "extracted_files_missing"):
            self.probe.inspect_files(self.output, loader_contracts=True)

    def test_cache_above_four_mib_is_rejected_before_plist_parsing(self):
        (self.output / "System/Library/xpc/launchd.plist").write_bytes(b"X" * (4*1024**2+1))
        with self.assertRaisesRegex(self.probe.build.ProbeError, "extracted_file_size_invalid"):
            self.probe.inspect_files(self.output, loader_contracts=True)

    def test_cache_table_failure_preserves_partial_metadata_but_not_acceptance(self):
        cache = bytearray(self.files["System/Library/xpc/launchd.plist"])
        struct.pack_into(">Q", cache, len(cache)-24, 50001)
        (self.output / "System/Library/xpc/launchd.plist").write_bytes(cache)
        with patch.object(self.probe, "REFERENCE_IDENTITY_HASHES", self.hashes):
            with self.assertRaises(self.probe.FileInspectionError) as caught:
                self.probe.inspect_files(self.output, loader_contracts=True)
        partial = caught.exception.observations
        self.assertEqual(partial["loader_contracts"]["dyld"]["file_type"], 7)
        self.assertEqual(partial["launch_cache_table_observation"]["object_count"], 50001)
        self.assertNotIn("launch_cache", partial["loader_contracts"])
        self.assertEqual(partial["flash_clearance"], "BLOCKED")

    def test_collector_reports_partial_failure_without_accepting_or_exporting_input(self):
        output = self.output / "collector"
        partial = {"launch_cache_table_observation": {"object_count": 50001}}
        def fake_key(url, destination):
            (destination / "public-restore-key-source.json").write_text(json.dumps({
                "https_host": "wkms-public.apple.com", "redirect_hops": 0,
            }))
            return "0" * 64
        replacements = {
            "fetch_prefix": {"return_value": b"original-header-fixture"},
            "fcs_url": {"return_value": "https://wkms-public.apple.com/fcs-keys/fixture"},
            "fetch_public_restore_key": {"side_effect": fake_key},
            "unpack_tool": {"return_value": output / "tool"},
            "run_extract": {"return_value": 0},
            "inspect_files": {"side_effect": self.probe.FileInspectionError("launch_cache_table_invalid", partial)},
        }
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(self.probe.build.host, "collect",
                                            return_value={"metadata_checks_passed": True}))
            stack.enter_context(patch.object(self.probe.urllib.request, "urlopen",
                                            return_value=io.BytesIO(b"archive-fixture")))
            for name, options in replacements.items():
                stack.enter_context(patch.object(self.probe, name, **options))
            report = self.probe.collect(output, loader_contracts=True)
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["error"], "launch_cache_table_invalid")
        self.assertEqual(report["partial_file_checks"], partial)
        self.assertFalse(report["binary_or_key_exported"])
        self.assertNotIn("actual_files", report)


if __name__ == "__main__":
    unittest.main()
