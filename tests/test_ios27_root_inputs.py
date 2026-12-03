"""Original stored-member/workspace fixtures, never firmware or personal files."""

import hashlib
import http.client
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import struct
import unittest
from unittest.mock import patch
import zipfile
import zlib


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_inputs", ROOT / "scripts/ios27-root-inputs.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class RootInputTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/root-input-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.payload = b"original-inert-stored-fixture"*256
        self.member = {"component": "OS", "member": "fixture.aea", "bytes": len(self.payload),
                       "data_offset": 100, "header_offset": 0, "sha384": hashlib.sha384(self.payload).hexdigest()}

    def marker(self):
        data = {"purpose": "ios27-private-root-staging", "workspace_created_fresh": True,
                "repository": "MegaMind2566/ios-s10plus-exynos", "owner_only_acl_verified": True}
        (self.root / ".workspace-owner.json").write_text(json.dumps(data), encoding="utf-8-sig")

    def test_workspace_requires_the_owned_marker_but_never_reuses_an_existing_batch(self):
        with self.assertRaises(probe.input_probe.build.ProbeError):
            probe.checked_workspace(self.root)
        (self.root / ".workspace-owner.json").write_text("[]", encoding="utf-8-sig")
        with self.assertRaises(probe.input_probe.build.ProbeError):
            probe.checked_workspace(self.root)
        self.marker()
        self.assertEqual(probe.checked_workspace(self.root), self.root.resolve())
        batch = self.root / "inputs-01"
        batch.mkdir()
        owner = batch / "owner.fixture"
        owner.write_text("retain")
        with patch.object(probe, "checked_workspace", return_value=self.root), \
                patch.object(probe.appos, "ArchiveRanges") as ranges:
            result = probe.collect(self.root, "inputs-01")
        self.assertEqual(result["status"], "FAILED")
        ranges.assert_not_called()
        self.assertEqual(owner.read_text(), "retain")

    def test_stored_component_requires_crc_reference_hash_and_independent_readback(self):
        class Fetch:
            requests, fetched, reserved = 0, 0, 0
            def read_range(inner, offset, length):
                inner.requests += 1
                inner.fetched += length
                return self.payload[offset-100:offset-100+length]
        result = probe.acquire_stored(self.member, zlib.crc32(self.payload), Fetch(), self.root)
        self.assertEqual((self.root / "fixture.aea").read_bytes(), self.payload)
        self.assertTrue(result["manifest_digest_matched"])
        self.assertTrue(result["independent_readback_matched"])
        self.assertFalse((self.root / "fixture.aea.partial").exists())

    def test_wrong_digest_or_crc_never_accepts_a_component(self):
        class Fetch:
            def read_range(inner, offset, length):
                return self.payload[offset-100:offset-100+length]
        for key in ("crc", "digest"):
            output = self.root / key
            output.mkdir()
            member = {**self.member, "sha384": "0"*96} if key == "digest" else self.member
            crc = zlib.crc32(self.payload) ^ (1 if key == "crc" else 0)
            with self.assertRaises(probe.input_probe.build.ProbeError):
                probe.acquire_stored(member, crc, Fetch(), output)
            self.assertFalse((output / "fixture.aea").exists())
            self.assertTrue((output / "fixture.aea.partial").exists())

    def test_body_transport_refuses_other_spans_large_reads_and_full_responses(self):
        with patch.object(probe, "MEMBERS", (self.member,)):
            fetch = probe.StoredRanges()
        with patch.object(fetch.opener, "open") as opened:
            for offset, length in ((0, 4), (100, (8 << 20)+1), (100+len(self.payload)-1, 2)):
                with self.assertRaises(probe.input_probe.build.ProbeError):
                    fetch.read_range(offset, length)
            opened.assert_not_called()
        class Response(io.BytesIO):
            status, headers = 200, {}
            def geturl(inner):
                return probe.input_probe.IPSW_URL
        with patch.object(fetch.opener, "open", return_value=Response(b"")):
            with self.assertRaises(probe.input_probe.build.ProbeError):
                fetch.read_range(100, 4)

    def test_metadata_requires_stored_exact_fixed_members_and_unique_paths(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.writestr("fixture.aea", self.payload)
        with zipfile.ZipFile(io.BytesIO(buffer.getvalue())) as archive, \
                patch.object(probe, "MEMBERS", (self.member,)), patch.object(probe, "ZIP_ENTRIES", 1):
            result = probe.checked_metadata(archive)
            self.assertEqual(result["OS"], zlib.crc32(self.payload))
            archive.infolist()[0].compress_type = zipfile.ZIP_DEFLATED
            with self.assertRaises(probe.input_probe.build.ProbeError):
                probe.checked_metadata(archive)

    def test_local_header_name_and_extra_length_must_bind_the_exact_body_offset(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.writestr("fixture.aea", self.payload)
        data = buffer.getvalue()
        member = {**self.member, "data_offset": 30+len("fixture.aea")}
        with patch.object(probe, "MEMBERS", (member,)):
            probe.checked_local_offsets(io.BytesIO(data))
            changed = bytearray(data)
            struct.pack_into("<H", changed, 28, 1)
            with self.assertRaises(probe.input_probe.build.ProbeError):
                probe.checked_local_offsets(io.BytesIO(changed))

    def test_failed_body_requests_reserve_bytes_before_any_retry(self):
        with patch.object(probe, "MEMBERS", (self.member,)):
            fetch = probe.StoredRanges()
        fetch.request_limit = 3
        class Response(io.BytesIO):
            status, headers = 200, {}
            def geturl(inner):
                return probe.input_probe.IPSW_URL
        with patch.object(fetch.opener, "open", return_value=Response(b"")):
            with self.assertRaises(probe.input_probe.build.ProbeError):
                fetch.read_range(100, len(self.payload))
        with patch.object(fetch.opener, "open") as opened:
            with self.assertRaises(probe.input_probe.build.ProbeError):
                fetch.read_range(100, 1)
            opened.assert_not_called()

    def test_positive_body_range_requires_exact_transport_identity_and_length(self):
        with patch.object(probe, "MEMBERS", (self.member,)):
            fetch = probe.StoredRanges()
        class Response(io.BytesIO):
            status = 206
            headers = {"Content-Range": f"bytes 100-103/{probe.input_probe.RESTORE_SIZE}",
                       "Content-Encoding": "identity"}
            def geturl(inner):
                return probe.input_probe.IPSW_URL
        with patch.object(fetch.opener, "open", return_value=Response(self.payload[:4])):
            self.assertEqual(fetch.read_range(100, 4), self.payload[:4])
        self.assertEqual((fetch.requests, fetch.fetched, fetch.reserved), (1, 4, 4))

    def test_disk_readback_failure_is_not_accepted_after_network_hash_passes(self):
        class Fetch:
            def read_range(inner, offset, length):
                return self.payload[offset-100:offset-100+length]
        with patch.object(probe, "disk_digest", return_value=(len(self.payload), "0"*96)):
            with self.assertRaisesRegex(probe.input_probe.build.ProbeError, "root_component_readback_mismatch"):
                probe.acquire_stored(self.member, zlib.crc32(self.payload), Fetch(), self.root)
        self.assertFalse((self.root / "fixture.aea").exists())

    def test_acceptance_never_overwrites_an_intervening_destination_file(self):
        class Fetch:
            def read_range(inner, offset, length):
                return self.payload[offset-100:offset-100+length]
        original_link = probe.os.link
        def intervene(source, destination):
            destination.write_bytes(b"retain-owner-file")
            return original_link(source, destination)
        with patch.object(probe.os, "link", side_effect=intervene), self.assertRaises(FileExistsError):
            probe.acquire_stored(self.member, zlib.crc32(self.payload), Fetch(), self.root)
        self.assertEqual((self.root / "fixture.aea").read_bytes(), b"retain-owner-file")

    def test_complete_original_batch_uses_local_appos_and_keeps_all_runtime_gates_blocked(self):
        self.marker()
        app_source = self.root / "out/experiments/ios27-appos-input-01/AppOS.dmg"
        app_source.parent.mkdir(parents=True)
        app_source.write_bytes(self.payload)
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
            for name in ("first.aea", "second.aea"):
                archive.writestr(name, self.payload)
        zipped = buffer.getvalue()
        with zipfile.ZipFile(io.BytesIO(zipped)) as archive:
            members = tuple({**self.member, "component": f"component-{index}", "member": info.filename,
                             "header_offset": info.header_offset,
                             "data_offset": info.header_offset+30+len(info.filename)}
                            for index, info in enumerate(archive.infolist()))
        class Metadata(io.BytesIO):
            requests, fetched = 0, 0
        class Fetch:
            requests = fetched = reserved = 0
            byte_limit = 2*len(self.payload)
            request_limit = 2
            def read_range(inner, offset, length):
                inner.requests += 1
                inner.fetched += length
                return zipped[offset:offset+length]
        with patch.object(probe, "ROOT", self.root), patch.object(probe, "MEMBERS", members), \
                patch.object(probe, "ZIP_ENTRIES", 2), patch.object(probe, "StoredRanges", return_value=Fetch()), \
                patch.object(probe.appos, "ArchiveRanges", return_value=Metadata(zipped)), \
                patch.object(probe.appos, "MEMBER_BYTES", len(self.payload)), \
                patch.object(probe.appos, "MEMBER_SHA384", hashlib.sha384(self.payload).hexdigest()):
            result = probe.collect(self.root, "inputs-e2e")
        self.assertEqual(result["status"], "FIXED_ROOT_INPUT_BYTES_VERIFIED")
        self.assertEqual(len(result["components"]), 3)
        self.assertEqual(result["body_range_requests"], 2)
        self.assertEqual(result["components"][0]["network_requests"], 0)
        self.assertFalse(result["filesystem_mounted"])
        self.assertFalse(result["populated_root_exists"])
        self.assertFalse(result["phone_access"])
        self.assertEqual(result["flash_clearance"], "BLOCKED")

    def test_incomplete_http_response_is_retained_as_failure_not_a_ready_batch(self):
        self.marker()
        class Metadata(io.BytesIO):
            requests, fetched = 0, 0
            def read(inner, size=-1):
                raise http.client.IncompleteRead(b"original-fixture", None)
        with patch.object(probe, "MEMBERS", (self.member,)), \
                patch.object(probe, "copy_appos", return_value={"component": "AppOS", "network_requests": 0}), \
                patch.object(probe.appos, "ArchiveRanges", return_value=Metadata(b"x"*32)):
            result = probe.collect(self.root, "inputs-protocol")
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["error"], "root_input_http_protocol_error")
        self.assertEqual(json.loads((self.root / "inputs-protocol/report.json").read_text()), result)

    def test_ciphertext_transfer_cannot_accept_a_plaintext_manifest_reference(self):
        class Fetch:
            def read_range(inner, offset, length):
                return self.payload[offset-100:offset-100+length]
        member = {**self.member, "sha384": hashlib.sha384(b"different-plaintext-fixture").hexdigest(),
                  "reference_domain": "authenticated_plaintext"}
        result = probe.transfer_aea_ciphertext(member, zlib.crc32(self.payload), Fetch(), self.root)
        self.assertEqual(result["status"], "AWAITING_AUTHENTICATED_PLAINTEXT_REFERENCE")
        self.assertFalse(result["manifest_digest_matched"])
        self.assertTrue(result["ciphertext_readback_matched"])
        self.assertFalse((self.root / "fixture.aea").exists())
        self.assertEqual((self.root / "fixture.aea.partial").read_bytes(), self.payload)

    def test_default_collector_blocks_aea_before_network_without_a_layered_verifier(self):
        self.marker()
        with patch.object(probe.appos, "ArchiveRanges") as metadata, \
                patch.object(probe, "StoredRanges") as body:
            result = probe.collect(self.root, "blocked-domain")
        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["error"], "root_authenticated_plaintext_pipeline_required")
        metadata.assert_not_called()
        body.assert_not_called()
        self.assertFalse((self.root / "blocked-domain").exists())

    def test_selected_transport_cannot_read_or_reserve_another_component(self):
        selected = next(member for member in probe.MEMBERS if member["component"] == "SystemOS")
        fetch = probe.StoredRanges(components=("SystemOS",))
        self.assertEqual(fetch.byte_limit, selected["bytes"])
        self.assertEqual(fetch.request_limit, 288)
        self.assertEqual(fetch.members, (selected,))
        with patch.object(fetch.opener, "open") as opened:
            with self.assertRaises(probe.input_probe.build.ProbeError):
                fetch.read_range(71, 4)
            opened.assert_not_called()
        for components in ((), ("OS", "OS"), ("Other",)):
            with self.assertRaises(probe.input_probe.build.ProbeError):
                probe.StoredRanges(components=components)


if __name__ == "__main__":
    unittest.main()
