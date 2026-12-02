"""Original tool/archive/report fixtures; never real Go or Apple binaries."""

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("cache_probe", ROOT / "scripts/ios27-cache-probe.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class SharedCacheProbeTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/shared-cache-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_wrong_host_and_existing_output_stop_before_download(self):
        for correct_host, output in ((False, self.root / "wrong-host"), (True, self.root)):
            with patch.object(probe.input_probe.build.host, "collect",
                              return_value={"metadata_checks_passed": correct_host}):
                with patch.object(probe.urllib.request, "urlopen") as download, \
                        patch.object(probe, "fetch_systemos_prefix") as prefix:
                    report = probe.collect(output)
            self.assertEqual(report["status"], "FAILED")
            download.assert_not_called()
            prefix.assert_not_called()
        self.assertFalse((self.root / "wrong-host").exists())

    def test_tool_digest_mismatch_and_symlink_archive_never_create_output(self):
        destination = self.root / "sdk"
        with self.assertRaises(probe.input_probe.build.ProbeError):
            probe.unpack_go(b"not-a-go-toolchain", destination)
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            item = tarfile.TarInfo("go/bin/go")
            item.type, item.linkname = tarfile.SYMTYPE, "../../outside"
            archive.addfile(item)
        data = stream.getvalue()
        with patch.object(probe, "GO_SIZE", len(data)), patch.object(probe, "GO_SHA256", hashlib.sha256(data).hexdigest()):
            with self.assertRaises(probe.input_probe.build.ProbeError):
                probe.unpack_go(data, destination)
        self.assertFalse(destination.exists())

    def test_structurally_valid_sdk_still_requires_the_pinned_digest(self):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            for name in ("go/bin/go", "go/LICENSE", "go/PATENTS"):
                item = tarfile.TarInfo(name)
                item.size = len(b"original-fixture")
                archive.addfile(item, io.BytesIO(b"original-fixture"))
        data = stream.getvalue()
        with patch.object(probe, "GO_SIZE", len(data)):
            with self.assertRaisesRegex(probe.input_probe.build.ProbeError, "go_sdk_digest_mismatch"):
                probe.unpack_go(data, self.root / "sdk")
        self.assertFalse((self.root / "sdk").exists())

    def test_systemos_prefix_requires_exact_partial_response(self):
        class Response(io.BytesIO):
            status, headers = 200, {}

            def geturl(self):
                return probe.input_probe.IPSW_URL
        with patch.object(probe.input_probe, "apple_opener") as opener:
            opener.return_value.open.return_value = Response(b"full-image-refused")
            with self.assertRaisesRegex(probe.input_probe.build.ProbeError, "systemos_prefix_response_invalid"):
                probe.fetch_systemos_prefix()
            request = opener.return_value.open.call_args.args[0]
            self.assertEqual(request.headers["Range"], "bytes=8184688763-8184690934")

    def test_go_environment_does_not_inherit_owner_credentials_or_global_configuration(self):
        with patch.dict(os.environ, {"OWNER_CREDENTIAL_FIXTURE": "never-pass-to-child"}):
            env = probe.command_environment(self.root, self.root / "sdk/go/bin/go")
        self.assertNotIn("OWNER_CREDENTIAL_FIXTURE", env)
        self.assertEqual(env["GOENV"], "off")
        self.assertEqual(env["GOTOOLCHAIN"], "local")
        self.assertEqual(env["GOWORK"], "off")
        self.assertEqual(env["GOVCS"], "*:off")
        self.assertEqual(Path(env["HOME"]), self.root / "home")
        self.assertEqual(env["GOPROXY"], "https://proxy.golang.org")

    def report_fixture(self):
        return {
            "status": "READ_ONLY_CACHE_PREFIX_READ", "phase": "cache_prefix",
            "binary_or_key_exported": False, "full_cache_read": False,
            "range_requests": 5, "fetched_bytes": 65536, "image_format": "naked_apfs", "path_variant": 0,
            "prefix": {"file_bytes": 1 << 30, "prefix_bytes": 65536, "prefix_sha256": "a" * 64},
        }

    def test_helper_report_is_numeric_allowlisted_metadata_not_arbitrary_output(self):
        valid = self.report_fixture()
        self.assertEqual(probe.validate_helper_report(valid), valid)
        for name, value in (("range_requests", 1025), ("fetched_bytes", 256*1024**2+1),
                            ("image_format", "unredacted-payload"), ("path_variant", True),
                            ("binary_or_key_exported", True), ("error", "raw private diagnostic"),
                            ("PRIVATE", "fixture")):
            changed = {**valid, name: value}
            with self.subTest(name=name), self.assertRaises(probe.input_probe.build.ProbeError):
                probe.validate_helper_report(changed)

    def test_failed_helper_cannot_be_accepted_as_prefix_success(self):
        report = {"status": "FAILED", "phase": "systemos_apfs", "error": "systemos_layout_refused",
                  "binary_or_key_exported": False, "full_cache_read": False}
        self.assertEqual(probe.validate_helper_report(report)["status"], "FAILED")
        for key, value in (("error", "raw private diagnostic"), ("error", []),
                           ("phase", []), ("image_format", "raw private diagnostic")):
            with self.subTest(key=key, value=value), self.assertRaises(probe.input_probe.build.ProbeError):
                probe.validate_helper_report({**report, key: value})

    def test_family_mode_requires_bounded_metadata_and_never_accepts_payload_claims(self):
        family = {
            "subcache_members_verified": 79, "mapping_count": 80, "slide_region_count": 40,
            "header_bytes_read": 80*65536, "header_set_sha256": "b"*64,
            "uuid_membership_verified": True, "global_mapping_nonoverlap": True,
            "maximum_mapped_end": 13012090880, "fits_seven_gib_all_slides": True,
            "baseline_slide_formats_present": True, "slide_versions": [5], "slide_page_bytes": [16384],
            "all_payloads_verified": False, "signatures_verified": False, "kernel_runtime": "NOT_RUN",
        }
        report = {**self.report_fixture(), "family": family}
        self.assertEqual(probe.validate_helper_report(report, family=True)["family"], family)
        with self.assertRaises(probe.input_probe.build.ProbeError):
            probe.validate_helper_report(report)
        for key, value in (("subcache_members_verified", 78), ("all_payloads_verified", True),
                           ("header_bytes_read", 80*65536+1), ("slide_versions", ["raw private data"])):
            with self.subTest(key=key), self.assertRaises(probe.input_probe.build.ProbeError):
                probe.validate_helper_report({**report, "family": {**family, key: value}}, family=True)

    def test_failed_family_observations_are_numeric_and_never_acceptance(self):
        observed = {"table_offset": 70000, "entry_count": 79, "entry_bytes": 56, "prefix_bytes": 65536,
                    "file_bytes": 802816, "table_fits_prefix": False, "table_fits_file": True}
        report = {"status": "FAILED", "phase": "cache_family_metadata", "error": "family_table_refused",
                  "binary_or_key_exported": False, "full_cache_read": False, "family_observation": observed}
        self.assertEqual(probe.validate_helper_report(report, family=True)["status"], "FAILED")
        for key, value in (("table_offset", "raw private data"), ("entry_count", True), ("PRIVATE", "fixture")):
            with self.assertRaises(probe.input_probe.build.ProbeError):
                probe.validate_helper_report({**report, "family_observation": {**observed, key: value}}, family=True)

    def test_command_failure_retains_categories_not_raw_compiler_output(self):
        private = b"OWNER_FIXTURE_DO_NOT_EXPORT\nundefined: privateIdentifier\n"
        def failed_run(args, **options):
            options["stdout"].write(private)
            return probe.subprocess.CompletedProcess(args, 1)
        report = {"commands": []}
        with patch.object(probe.subprocess, "run", side_effect=failed_run):
            with self.assertRaisesRegex(probe.input_probe.build.ProbeError, "go_helper_build_failed"):
                probe.run_command(self.root, {}, ["fixture-compiler"], "go_helper_build", report)
        self.assertIn("go_api_undefined", report["commands"][0]["go_diagnostic_categories"])
        self.assertNotIn("OWNER_FIXTURE", json.dumps(report))
        self.assertNotIn("privateIdentifier", json.dumps(report))

    def test_workflow_is_separate_manual_public_standard_runner_without_export(self):
        workflow = json.loads((ROOT / ".github/workflows/ios27-cache-probe.yml").read_text())
        self.assertEqual(workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["jobs"]), {"inspect"})
        job = workflow["jobs"]["inspect"]
        self.assertEqual(job["if"], "github.event.repository.visibility == 'public'")
        self.assertEqual((job["runs-on"], job["timeout-minutes"]), ("xcode-27", 15))
        existing = json.loads((ROOT / ".github/workflows/ios27-input-probe.yml").read_text())["jobs"]["inspect"]
        self.assertEqual(job["steps"][:2], existing["steps"][:2])
        self.assertEqual(job["env"], existing["env"])
        self.assertEqual(job["steps"][2]["run"],
                         "python3 scripts/ios27-cache-probe.py --output out/ios27-cache-01")
        self.assertEqual(len(job["steps"]), 3)
        for unsafe in ("upload", "secrets.", "continue-on-error"):
            self.assertNotIn(unsafe, json.dumps(workflow))

    def test_family_workflow_changes_only_fixed_mode_and_output(self):
        prefix = json.loads((ROOT / ".github/workflows/ios27-cache-probe.yml").read_text())
        family = json.loads((ROOT / ".github/workflows/ios27-cache-family.yml").read_text())
        expected = json.loads(json.dumps(prefix))
        expected["name"] = "Read-only iOS 27 cache-family metadata"
        expected["jobs"]["inspect"]["steps"][2] = {
            "name": "Inspect only cache-family headers and slide metadata",
            "run": "python3 scripts/ios27-cache-probe.py --output out/ios27-cache-family-01 --family",
            "timeout-minutes": 12,
        }
        self.assertEqual(family, expected)


if __name__ == "__main__":
    unittest.main()
