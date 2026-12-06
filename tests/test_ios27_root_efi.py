"""Original source/receipt fixtures; not EFI compilation or handset evidence."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_efi", ROOT / "scripts/prepare-ios27-efi.py")
efi = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(efi)
LOADER = ('#include "b2l_kernel_build_profile.h"\n'
          '#if B2L_WITH_USERSPACE_BOOTSTRAP\n'
          '#error "This loader requires the kernel-only profile"\n'
          '#endif\nconst char args[]="rd=b2l-userdata b2l_userspace_bootstrap=0 exception_log_max_pid=4096";\n')


class RootEfiTests(unittest.TestCase):
    def test_only_explicit_profile_guard_and_unique_diagnostic_boot_tokens_change(self):
        with mock.patch.object(efi, "LOADER_SHA256", hashlib.sha256(LOADER.encode()).hexdigest()):
            actual = efi.transform_loader(LOADER.encode()).decode()
        self.assertIn("#if !B2L_WITH_USERSPACE_BOOTSTRAP", actual)
        self.assertEqual(actual.count("b2l_userspace_bootstrap=1"), 1)
        self.assertEqual(actual.count("b2l_ios27_diagnostics=1"), 1)
        self.assertIn("rd=b2l-userdata", actual)
        self.assertIn("exception_log_max_pid=4096", actual)

    def test_ui_inject_adds_the_boot_arg_only_when_requested(self):
        with mock.patch.object(efi, "LOADER_SHA256", hashlib.sha256(LOADER.encode()).hexdigest()):
            default = efi.transform_loader(LOADER.encode()).decode()
            injected = efi.transform_loader(LOADER.encode(), ui_inject=True).decode()
        self.assertNotIn("b2l_inject=1", default)
        self.assertEqual(injected.count("b2l_inject=1"), 1)
        self.assertIn("b2l_userspace_bootstrap=1 b2l_ios27_diagnostics=1 b2l_inject=1", injected)

    def test_changed_nonbyte_or_already_profiled_loader_refuses(self):
        for value in (b"", LOADER.encode(), None, LOADER):
            with self.subTest(value=type(value).__name__), self.assertRaises(efi.RootEfiError):
                efi.transform_loader(value)

    def test_missing_or_duplicate_boot_token_refuses_even_with_fixture_digest(self):
        for source in (LOADER.replace("b2l_userspace_bootstrap=0", ""),
                       LOADER+"b2l_userspace_bootstrap=0"):
            with mock.patch.object(efi, "LOADER_SHA256", hashlib.sha256(source.encode()).hexdigest()), \
                    self.assertRaises(efi.RootEfiError):
                efi.transform_loader(source.encode())

    def parent(self, port, output, profile):
        output.mkdir()
        folder = output / "XnuLoader"
        folder.mkdir()
        (folder / "XnuLoader.c").write_bytes(LOADER.encode())
        dt = '#include "b2l_cpu_topology.h"\n'+"\n".join(old for old, _ in efi.n104.DT_EDGES)
        (folder / "DeviceTree.c").write_bytes(dt.encode())
        (folder / efi.base.kernel.PROFILE_HEADER_NAME).write_bytes(efi.base.kernel.PROFILE_HEADER.encode())
        report = {"status": "PREPARED", "profile": "kernel-only", "port_revision": efi.base.kernel.PORT_REVISION,
                  "files": {p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in folder.iterdir()}}
        (output / "preparation.json").write_text(json.dumps(report))
        return report

    def test_fresh_matched_receipt_preserves_baseline_and_rehashes_all_final_files(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(efi.base, "prepare", side_effect=self.parent), \
                mock.patch.object(efi, "LOADER_SHA256", hashlib.sha256(LOADER.encode()).hexdigest()):
            output = Path(temporary) / "new"
            report = efi.prepare(Path(temporary) / "port", output)
            self.assertEqual(report["status"], "PREPARED")
            self.assertEqual(report["profile"], efi.PROFILE)
            self.assertTrue(report["bootstrap_enabled"])
            self.assertTrue(report["diagnostic_optin"])
            self.assertEqual(json.loads((output / "preparation.json").read_text())["profile"], "kernel-only")
            self.assertEqual(json.loads((output / "matched-efi.json").read_text()), report)
            for name, digest in report["files"].items():
                self.assertEqual(hashlib.sha256((output / name).read_bytes()).hexdigest(), digest)
            self.assertEqual((output / "XnuLoader/b2l-ios27-profile.h").read_text(), efi.n104.profile_header())

    def test_failed_derivative_retains_failed_not_prepared_matched_receipt(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(efi.base, "prepare", side_effect=self.parent):
            output = Path(temporary) / "failed"
            with self.assertRaises(efi.RootEfiError):
                efi.prepare(Path(temporary) / "port", output)
            self.assertEqual(json.loads((output / "matched-efi.json").read_text())["status"], "FAILED")
            self.assertTrue((output / "preparation.json").exists())

    def test_existing_output_refuses_before_parent_preparation(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(efi.base, "prepare") as parent:
            output = Path(temporary)
            marker = output / "retain"
            marker.write_bytes(b"owner")
            with self.assertRaises(efi.RootEfiError):
                efi.prepare(output / "port", output)
            parent.assert_not_called()
            self.assertEqual(marker.read_bytes(), b"owner")

    def test_optional_product_tree_adds_only_binary_product_property_to_matched_source(self):
        value = bytes(range(20))
        product = {"product-id": base64.b64encode(value).decode("ascii")}
        tree = {"device-tree": {"model": "iPhone12,1", "target-type": "N104",
                                "children": [{"product": product}]}}
        data = json.dumps(tree).encode()
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(efi.base, "prepare", side_effect=self.parent), \
                mock.patch.object(efi, "LOADER_SHA256", hashlib.sha256(LOADER.encode()).hexdigest()):
            root = Path(temporary)
            path = root / "tree.json"
            path.write_bytes(data)
            with mock.patch.object(efi.n104, "PRODUCT_TREE_PIN", (len(data), hashlib.sha256(data).hexdigest())):
                plain, variant = root / "plain", root / "variant"
                efi.prepare(root / "port", plain)
                report = efi.prepare(root / "port", variant, product_tree=path)
                baseline = (plain / "XnuLoader/DeviceTree.c").read_text()
                changed = (variant / "XnuLoader/DeviceTree.c").read_text()
                self.assertNotIn('"product-id"', baseline)
                self.assertEqual(changed.count('"product-id"'), 1)
                self.assertIn('prop(&w, &product, "product-id", product_id, sizeof(product_id));', changed)
                self.assertIn(", ".join(f"0x{byte:02x}" for byte in value), changed)
                self.assertTrue(report["n104_product_id"])
                self.assertEqual({name for name in report["files"] if
                                  (plain / name).read_bytes() != (variant / name).read_bytes()}, {"XnuLoader/DeviceTree.c"})

                # The pin is checked on the actual bytes, before making an output.
                for bad in (data[:-1], data + b"\n", data.replace(b"N104", b"D940")):
                    path.write_bytes(bad)
                    with self.assertRaises(efi.RootEfiError):
                        efi.prepare(root / "port", root / "refused", product_tree=path)
                    self.assertFalse((root / "refused").exists())
