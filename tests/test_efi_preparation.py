"""Original fixtures for an offline, kernel-only EFI source profile."""

import importlib.util
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_kernel_preparation as fixtures


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepare_efi", ROOT / "scripts/prepare-efi.py")
efi = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(efi)
LOADER = (
    "/* original fixture notice */\n#include <Uefi.h>\n"
    'const char *arguments = "b2l_diag=1 b2l_userspace_bootstrap=1";\n'
)


class EfiPreparationTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out" / "efi-unit-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.output = self.root / "efi"
        self.source.mkdir()
        self.git = fixtures.PreparationTests.git
        self.git(self.source, "init", "-q")
        for name, text in {
            "uefi/XnuLoader/XnuLoader.c": LOADER,
            "uefi/B2LXnuPkg.dsc": "# original DSC fixture\n",
            "common/cache/cache.h": "/* original cache fixture */\n",
            "common/smp/smp.h": "/* original SMP fixture */\n",
            "common/memory/ram.h": "/* original memory fixture */\n",
            ".gitignore": "out/\n",
        }.items():
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        self.git(self.source, "add", ".")
        self.git(self.source, "commit", "-qm", "Original EFI fixture")
        revision = self.git(self.source, "rev-parse", "HEAD").decode().strip()
        guard = patch.object(efi.kernel, "PORT_REVISION", revision)
        guard.start()
        self.addCleanup(guard.stop)

    def test_transform_keeps_other_arguments_and_requires_the_shared_off_profile(self):
        transformed = efi.transform_loader(LOADER)
        self.assertIn("/* original fixture notice */", transformed)
        self.assertIn("b2l_diag=1", transformed)
        self.assertIn("b2l_userspace_bootstrap=0", transformed)
        self.assertNotIn("b2l_userspace_bootstrap=1", transformed)
        self.assertIn('#include "b2l_kernel_build_profile.h"', transformed)
        self.assertIn("#if B2L_WITH_USERSPACE_BOOTSTRAP\n#error", transformed)
        for invalid in (
            LOADER.replace("b2l_userspace_bootstrap=1", "unknown=1"),
            LOADER + LOADER,
            transformed,
        ):
            with self.assertRaises(efi.kernel.PreparationError):
                efi.transform_loader(invalid)

    def test_real_git_staging_is_fresh_and_hashes_final_bytes(self):
        receipt = efi.prepare(self.source, self.output, "kernel-only")
        self.assertEqual(receipt["status"], "PREPARED")
        self.assertEqual(receipt["component"], "efi-loader")
        self.assertEqual(receipt["build"], "NOT_RUN")
        self.assertEqual(receipt["flash_clearance"], "BLOCKED")
        self.assertEqual(json.loads((self.output / "preparation.json").read_text()), receipt)
        self.assertEqual(
            (self.output / "XnuLoader/b2l_kernel_build_profile.h").read_text(),
            efi.kernel.PROFILE_HEADER,
        )
        for name, digest in receipt["files"].items():
            self.assertEqual(efi.digest((self.output / name).read_bytes()), digest)
        self.assertTrue((self.output / "XnuLoader/cache.h").is_file())
        self.assertTrue((self.output / "XnuLoader/smp.h").is_file())
        self.assertTrue((self.output / "XnuLoader/ram.h").is_file())
        self.assertEqual((self.source / "uefi/XnuLoader/XnuLoader.c").read_text(), LOADER)
        self.assertEqual(self.git(self.source, "status", "--porcelain"), b"")

    def test_invalid_profile_and_existing_output_refuse_without_git_or_mutation(self):
        with patch.object(efi.kernel, "git") as git:
            with self.assertRaisesRegex(efi.kernel.PreparationError, "unsupported_profile"):
                efi.prepare(self.source, self.output, "ios-bootstrap")
            git.assert_not_called()
        self.output.mkdir()
        marker = self.output / "owner.txt"
        marker.write_text("existing output")
        with patch.object(efi.kernel, "git") as git:
            with self.assertRaisesRegex(efi.kernel.PreparationError, "output_exists"):
                efi.prepare(self.source, self.output, "kernel-only")
            git.assert_not_called()
        self.assertEqual(marker.read_text(), "existing output")

    def test_dirty_source_and_output_inside_input_refuse_before_output(self):
        with self.assertRaisesRegex(efi.kernel.PreparationError, "output_overlaps_input"):
            efi.prepare(self.source, self.source / "out/efi", "kernel-only")
        self.assertFalse((self.source / "out").exists())
        (self.source / "uefi/XnuLoader/XnuLoader.c").write_text("user modification")
        with self.assertRaisesRegex(efi.kernel.PreparationError, "input_not_clean"):
            efi.prepare(self.source, self.output, "kernel-only")
        self.assertFalse(self.output.exists())

    def test_final_input_change_retains_failed_receipt(self):
        validate = efi.kernel.validate_repo
        checks = 0

        def change_before_final_check(root, revision):
            nonlocal checks
            checks += 1
            if checks == 2:
                (self.source / "uefi/XnuLoader/XnuLoader.c").write_text("concurrent change")
            return validate(root, revision)

        with patch.object(efi.kernel, "validate_repo", side_effect=change_before_final_check):
            with self.assertRaisesRegex(efi.kernel.PreparationError, "input_not_clean"):
                efi.prepare(self.source, self.output, "kernel-only")
        receipt = json.loads((self.output / "preparation.json").read_text())
        self.assertEqual(receipt["status"], "FAILED")
        self.assertEqual(receipt["error"], "input_not_clean")
        self.assertEqual(receipt["flash_clearance"], "BLOCKED")

    def test_cli_errors_do_not_echo_arguments_or_touch_output(self):
        for arguments, error in (
            ([], "invalid_arguments"),
            (["--profile", "PRIVATE", "--port-source", str(self.source),
              "--output", str(self.output)], "unsupported_profile"),
        ):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(efi.main(arguments), 1)
            self.assertEqual(json.loads(output.getvalue())["error"], error)
            self.assertNotIn("PRIVATE", output.getvalue())
            self.assertNotIn(str(self.source), output.getvalue())
            self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
