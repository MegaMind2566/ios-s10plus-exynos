"""Original ZIP/range/output fixtures; never Apple image bytes."""

import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("appos_input", ROOT / "scripts/ios27-appos-input.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class AppOSInputTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/appos-input-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.payload = b"original-inert-fixture"*2048
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(probe.MEMBER, self.payload)
        self.zip_bytes = buffer.getvalue()
        self.archive = zipfile.ZipFile(io.BytesIO(self.zip_bytes))
        self.addCleanup(self.archive.close)
        self.info = self.archive.infolist()[0]

    def fixture_constants(self):
        return patch.multiple(probe, MEMBER_BYTES=len(self.payload), COMPRESSED_BYTES=self.info.compress_size,
                              MEMBER_OFFSET=0, ZIP_ENTRIES=1, MEMBER_SHA384=hashlib.sha384(self.payload).hexdigest())

    def test_deflated_fixed_member_is_accepted_only_after_complete_crc_length_and_digest(self):
        output = self.root / "image"
        output.mkdir()
        with self.fixture_constants():
            result = probe.acquire_member(self.archive, output)
        self.assertEqual((output / "AppOS.dmg").read_bytes(), self.payload)
        self.assertEqual(result["bytes"], len(self.payload))
        self.assertTrue(result["zip_crc_checked"])
        self.assertTrue(result["manifest_digest_matched"])
        self.assertFalse((output / "AppOS.dmg.partial").exists())

    def test_wrong_digest_never_publishes_an_accepted_image(self):
        output = self.root / "wrong"
        output.mkdir()
        observed = {}
        with self.fixture_constants(), patch.object(probe, "MEMBER_SHA384", "0"*96):
            with self.assertRaises(probe.input_probe.build.ProbeError):
                probe.acquire_member(self.archive, output, observed)
        self.assertFalse((output / "AppOS.dmg").exists())
        self.assertTrue((output / "AppOS.dmg.partial").exists())
        self.assertEqual(observed, {"actual_member_bytes": len(self.payload),
                                    "actual_member_sha384": hashlib.sha384(self.payload).hexdigest()})

    def test_bad_zip_crc_never_publishes_even_with_the_expected_output_digest(self):
        corrupt = bytearray(self.zip_bytes)
        directory = corrupt.index(b"PK\x01\x02")
        corrupt[directory+16] ^= 1
        output = self.root / "bad-crc"
        output.mkdir()
        with zipfile.ZipFile(io.BytesIO(corrupt)) as archive, self.fixture_constants():
            with self.assertRaises(zipfile.BadZipFile):
                probe.acquire_member(archive, output)
        self.assertFalse((output / "AppOS.dmg").exists())

    def test_intervening_destination_file_is_never_overwritten_at_acceptance(self):
        output = self.root / "intervening"
        output.mkdir()
        original_link = probe.os.link
        def intervene(source, destination):
            destination.write_bytes(b"owner-file-retained")
            return original_link(source, destination)
        with self.fixture_constants(), patch.object(probe.os, "link", side_effect=intervene):
            with self.assertRaises(FileExistsError):
                probe.acquire_member(self.archive, output)
        self.assertEqual((output / "AppOS.dmg").read_bytes(), b"owner-file-retained")
        self.assertTrue((output / "AppOS.dmg.partial").exists())

    def test_metadata_refuses_before_opening_a_wrong_or_oversized_member(self):
        for key, value in (("MEMBER_BYTES", len(self.payload)-1), ("COMPRESSED_BYTES", 1), ("MEMBER_OFFSET", 1)):
            output = self.root / key
            output.mkdir()
            with self.fixture_constants(), patch.object(probe, key, value), \
                    patch.object(self.archive, "open") as opened:
                with self.assertRaises(probe.input_probe.build.ProbeError):
                    probe.acquire_member(self.archive, output)
            opened.assert_not_called()

    def test_existing_output_refuses_before_network_or_overwrite(self):
        marker = self.root / "owner.fixture"
        marker.write_text("retain")
        with patch.object(probe, "ArchiveRanges") as ranges:
            self.assertEqual(probe.collect(self.root)["status"], "FAILED")
        ranges.assert_not_called()
        self.assertEqual(marker.read_text(), "retain")

    def test_range_reader_refuses_full_response_and_budget_overrun(self):
        reader = probe.ArchiveRanges()
        with patch.object(reader.opener, "open") as opened:
            with self.assertRaises(probe.input_probe.build.ProbeError):
                reader.read((8 << 20)+1)
            opened.assert_not_called()
        class Response(io.BytesIO):
            status, headers = 200, {}
            def geturl(self):
                return probe.input_probe.IPSW_URL
        with patch.object(reader.opener, "open", return_value=Response(b"not-a-range")):
            with self.assertRaises(probe.input_probe.build.ProbeError):
                reader.read(4)
        reader.requests = 24
        with patch.object(reader.opener, "open") as opened:
            with self.assertRaises(probe.input_probe.build.ProbeError):
                reader.read(4)
            opened.assert_not_called()

    def test_range_response_requires_exact_url_total_length_and_identity_encoding(self):
        class Response(io.BytesIO):
            status = 206
            headers = {"Content-Range": f"bytes 10-13/{probe.input_probe.RESTORE_SIZE}",
                       "Content-Encoding": "identity"}
            def geturl(self):
                return probe.input_probe.IPSW_URL
        reader = probe.ArchiveRanges()
        reader.seek(10)
        with patch.object(reader.opener, "open", return_value=Response(b"test")):
            self.assertEqual(reader.read(4), b"test")
        self.assertEqual((reader.tell(), reader.requests, reader.fetched), (14, 1, 4))

    def test_failed_requests_cannot_reuse_the_aggregate_byte_budget(self):
        class Response(io.BytesIO):
            status, headers = 200, {}
            def geturl(self):
                return probe.input_probe.IPSW_URL
        reader = probe.ArchiveRanges()
        for _ in range(2):
            with patch.object(reader.opener, "open", return_value=Response(b"")):
                with self.assertRaises(probe.input_probe.build.ProbeError):
                    reader.read(8 << 20)
        with patch.object(reader.opener, "open") as opened:
            with self.assertRaises(probe.input_probe.build.ProbeError):
                reader.read(1)
            opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
