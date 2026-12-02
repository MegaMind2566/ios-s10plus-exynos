"""Exercise the local preparer with real Git and small, original source fixtures."""

import contextlib
import difflib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_kernel_profile import PERSONA, EXEC


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepare_kernel_local", ROOT / "scripts/prepare-kernel.py")
preparer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preparer)


class PreparationTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out" / "preparer-unit-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.port = self.root / "port source"
        self.xnu = self.root / "xnu source"
        self.output = self.root / "prepared output"
        self.context = contextlib.ExitStack()
        self.addCleanup(self.context.close)
        for root in (self.port, self.xnu):
            root.mkdir()
            self.git(root, "init", "-q")
        base_exec = EXEC.replace('#include "b2l_exec_bootstrap_cache.h"\n', "").replace(
            "\terror = b2l_exec_bootstrap_cache(imgp, new_ptr_size);\n"
            "\tif (error) goto bad;\n", ""
        )
        self.write(self.xnu, "bsd/kern/kern_exec.c", base_exec)
        self.write(self.xnu, "APPLE_LICENSE", "Original licence fixture, not Apple source.\n")
        self.commit(self.xnu)
        patch_text = "".join(difflib.unified_diff(
            base_exec.splitlines(True), EXEC.splitlines(True),
            fromfile="a/bsd/kern/kern_exec.c", tofile="b/bsd/kern/kern_exec.c",
        ))
        self.write(self.port, "patches/0001-fixture.patch", patch_text)
        self.write(self.port, "scripts/prepare-xnu.sh",
                   'NEVER_EXECUTE_THIS_FILE\n"$repo_root/patches/0001-fixture.patch"\n')
        self.write(self.port, "scripts/build-userspace-bootstrap.py",
                   "raise RuntimeError('the private generator must never execute')\n")
        self.write(self.port, "xnu-overlay/bsd/kern/b2l_persona_seed.c", PERSONA)
        self.write(self.port, "xnu-overlay/bsd/kern/b2l_userspace_seed.h",
                   '#error "bootstrap include reached"\n')
        self.write(self.port, "common/cache/Cache.h", "/* cache source fixture */\n")
        self.write(self.port, "common/smp/Smp.h", "/* SMP source fixture */\n")
        self.write(self.port, ".gitignore", "out/\n")
        self.commit(self.port)
        self.write(self.port, "out/private-input.bin", "PRIVATE-FIXTURE-DO-NOT-COPY")
        self.context.enter_context(patch.object(preparer, "PORT_REVISION", self.head(self.port)))
        self.context.enter_context(patch.object(preparer, "XNU_REVISION", self.head(self.xnu)))
        self.context.enter_context(patch.object(preparer, "PATCH_COUNT", 1))

    @staticmethod
    def git(root, *args):
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT="0")
        return subprocess.check_output([
            "git", "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + os.devnull,
            "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false", "-C", str(root), *args,
        ], stderr=subprocess.DEVNULL, env=env)

    def head(self, root):
        return self.git(root, "rev-parse", "HEAD").decode().strip()

    def commit(self, root):
        self.git(root, "add", ".")
        self.git(root, "commit", "-qm", "Original test fixture")

    @staticmethod
    def write(root, name, text):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def repin_port(self):
        self.commit(self.port)
        self.context.enter_context(patch.object(preparer, "PORT_REVISION", self.head(self.port)))

    def prepare(self, selected_profile="kernel-only"):
        return preparer.prepare(self.port, self.xnu, self.output, selected_profile)

    def test_real_local_git_preparation_has_no_private_payload_or_input_mutation(self):
        report = self.prepare()
        self.assertEqual(report["status"], "PREPARED")
        self.assertEqual(report["profile"], "kernel-only")
        self.assertEqual(report["patch_count"], 1)
        self.assertEqual(report["build_clearance"], "BLOCKED")
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        self.assertFalse(report["phone_access"])
        self.assertFalse(report["generator_invoked"])
        self.assertEqual(json.loads((self.output / "preparation.json").read_text()), report)
        prepared = self.output / "xnu"
        self.assertIn("B2L_WITH_USERSPACE_BOOTSTRAP 0",
                      (prepared / "bsd/kern/b2l_kernel_build_profile.h").read_text())
        self.assertIn("B2L_WITH_USERSPACE_BOOTSTRAP",
                      (prepared / "bsd/kern/kern_exec.c").read_text())
        self.assertTrue((prepared / "bsd/kern/Cache.h").is_file())
        self.assertTrue((prepared / "iokit/Kernel/arm/Smp.h").is_file())
        self.assertFalse((prepared / "bsd/kern/b2l_userspace_payload.h").exists())
        self.assertFalse((prepared / "out/private-input.bin").exists())
        self.assertNotIn("PRIVATE-FIXTURE", json.dumps(report))
        for name, digest in {**report["copied_files"], **report["profile_files"]}.items():
            self.assertEqual(hashlib.sha256((prepared / name).read_bytes()).hexdigest(), digest)
        # Both maps describe final bytes, including the transformed persona file.
        self.assertEqual(
            report["copied_files"]["bsd/kern/b2l_persona_seed.c"],
            report["profile_files"]["bsd/kern/b2l_persona_seed.c"],
        )
        for root in (self.port, self.xnu):
            self.assertEqual(self.git(root, "status", "--porcelain"), b"")
        self.assertEqual((self.port / "xnu-overlay/bsd/kern/b2l_persona_seed.c").read_text(), PERSONA)

    def test_invalid_profile_refuses_before_subprocess_or_output(self):
        with patch.object(preparer, "run_command") as run:
            with self.assertRaisesRegex(preparer.PreparationError, "unsupported_profile"):
                self.prepare("ios26-bootstrap")
            run.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_existing_or_partial_output_is_never_reused_or_overwritten(self):
        self.output.mkdir()
        marker = self.output / "preparation.json"
        marker.write_text('{"status":"FAILED","profile":"other"}')
        with patch.object(preparer, "run_command") as run:
            with self.assertRaisesRegex(preparer.PreparationError, "output_exists"):
                self.prepare()
            run.assert_not_called()
        self.assertEqual(marker.read_text(), '{"status":"FAILED","profile":"other"}')

    def test_output_inside_an_input_refuses_before_mutation(self):
        self.output = self.port / "out/prepared"
        with self.assertRaisesRegex(preparer.PreparationError, "output_overlaps_input"):
            self.prepare()
        self.assertFalse(self.output.exists())

    def test_wrong_revision_and_dirty_inputs_do_not_create_output(self):
        with patch.object(preparer, "XNU_REVISION", "0" * 40):
            with self.assertRaisesRegex(preparer.PreparationError, "revision_mismatch"):
                self.prepare()
        self.write(self.xnu, "bsd/kern/kern_exec.c", "local user changes\n")
        with self.assertRaisesRegex(preparer.PreparationError, "input_not_clean"):
            self.prepare()
        self.assertFalse(self.output.exists())
        self.assertEqual((self.xnu / "bsd/kern/kern_exec.c").read_text(), "local user changes\n")

    def test_untracked_input_and_tampered_assume_unchanged_file_are_rejected(self):
        self.write(self.port, "not-tracked.txt", "untracked fixture\n")
        with self.assertRaisesRegex(preparer.PreparationError, "input_not_clean"):
            self.prepare()
        (self.port / "not-tracked.txt").unlink()
        name = "xnu-overlay/bsd/kern/b2l_persona_seed.c"
        self.git(self.port, "update-index", "--assume-unchanged", name)
        self.write(self.port, name, PERSONA + "unnoticed modification\n")
        with self.assertRaisesRegex(preparer.PreparationError, "tracked_content_mismatch"):
            self.prepare()
        self.assertFalse(self.output.exists())

    def test_invalid_patch_sequence_rejects_before_output(self):
        self.write(self.port, "scripts/prepare-xnu.sh",
                   '"$repo_root/patches/0001-fixture.patch"\n'
                   '"$repo_root/patches/0001-fixture.patch"\n')
        self.repin_port()
        with self.assertRaisesRegex(preparer.PreparationError, "patch_sequence_mismatch"):
            self.prepare()
        self.assertFalse(self.output.exists())

    def test_inventory_uses_the_requested_immutable_tree_not_moving_head(self):
        pinned = self.head(self.port)
        self.write(self.port, "newer.txt", "a later commit\n")
        self.commit(self.port)
        self.assertNotEqual(self.head(self.port), pinned)
        entries = preparer.tracked_entries(self.port, pinned)
        self.assertNotIn("newer.txt", entries)
        self.assertIn("scripts/prepare-xnu.sh", entries)

    def test_bad_patch_retains_failed_receipt_not_prepared_state(self):
        self.write(self.port, "patches/0001-fixture.patch", "not a patch\n")
        self.repin_port()
        with self.assertRaises(preparer.PreparationError):
            self.prepare()
        report = json.loads((self.output / "preparation.json").read_text())
        self.assertEqual(report["status"], "FAILED")
        self.assertIn("patch_0001", report["error"])
        self.assertFalse((self.output / "xnu/bsd/kern/b2l_kernel_build_profile.h").exists())
        self.assertEqual(self.git(self.port, "status", "--porcelain"), b"")
        self.assertEqual(self.git(self.xnu, "status", "--porcelain"), b"")

    def test_conflicting_overlay_is_not_allowed_to_overwrite_a_patched_file(self):
        self.write(self.port, "xnu-overlay/bsd/kern/kern_exec.c", "wrong overlay\n")
        self.repin_port()
        with self.assertRaisesRegex(preparer.PreparationError, "overlay_conflict"):
            self.prepare()
        self.assertEqual(
            json.loads((self.output / "preparation.json").read_text())["status"], "FAILED"
        )
        self.assertEqual((self.output / "xnu/bsd/kern/kern_exec.c").read_text(), EXEC)

    def test_cli_errors_are_generic_nonzero_and_do_not_echo_private_paths(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = preparer.main([
                "--profile", "PRIVATE-UNSUPPORTED",
                "--port-source", str(self.port),
                "--xnu-source", str(self.xnu),
                "--output", str(self.output),
            ])
        self.assertEqual(code, 1)
        self.assertNotIn("PRIVATE", output.getvalue())
        self.assertNotIn(str(self.port), output.getvalue())
        self.assertEqual(json.loads(output.getvalue())["error"], "unsupported_profile")

    def test_missing_cli_profile_has_no_side_effects(self):
        output = io.StringIO()
        with patch.object(preparer, "run_command") as run:
            with contextlib.redirect_stdout(output):
                self.assertEqual(preparer.main([]), 1)
            run.assert_not_called()
        self.assertEqual(json.loads(output.getvalue())["error"], "invalid_arguments")
        self.assertFalse(self.output.exists())

    def test_git_symlink_entry_rejects_even_when_checked_out_as_a_plain_file(self):
        name = "xnu-overlay/bsd/kern/link.h"
        self.git(self.port, "config", "core.symlinks", "false")
        self.write(self.port, name, "somewhere-outside")
        oid = self.git(self.port, "hash-object", "-w", name).decode().strip()
        self.git(self.port, "update-index", "--add", "--cacheinfo", "120000", oid, name)
        self.git(self.port, "commit", "-qm", "Symlink metadata fixture")
        self.context.enter_context(patch.object(preparer, "PORT_REVISION", self.head(self.port)))
        with self.assertRaisesRegex(preparer.PreparationError, "unsupported_source_entry"):
            self.prepare()
        self.assertFalse(self.output.exists())


class CommandBoundaryTests(unittest.TestCase):
    def test_commands_are_bounded_and_git_environment_overrides_are_removed(self):
        def finish(*args, **kwargs):
            kwargs["stdout"].write(b"public reading\n")
            return subprocess.CompletedProcess(args[0], 0)
        with patch.dict(os.environ, {"GIT_WORK_TREE": "PRIVATE-WORKTREE", "GIT_CONFIG_COUNT": "2"}):
            with patch.object(preparer.subprocess, "run", side_effect=finish) as run:
                self.assertEqual(preparer.run_command(["git", "--version"], "probe"),
                                 b"public reading\n")
        options = run.call_args.kwargs
        self.assertIs(options["shell"], False)
        self.assertEqual(options["timeout"], 120)
        self.assertEqual(options["stdin"], subprocess.DEVNULL)
        self.assertEqual(options["stderr"], subprocess.DEVNULL)
        self.assertNotEqual(options["stdout"], subprocess.PIPE)
        self.assertNotIn("GIT_WORK_TREE", options["env"])
        self.assertNotIn("GIT_CONFIG_COUNT", options["env"])
        self.assertEqual(options["env"]["GIT_CONFIG_GLOBAL"], os.devnull)

    def test_failure_timeout_and_large_output_never_expose_payloads(self):
        for error in (OSError("PRIVATE-PATH"), subprocess.TimeoutExpired("PRIVATE", 120)):
            with patch.object(preparer.subprocess, "run", side_effect=error):
                with self.assertRaisesRegex(preparer.PreparationError, "^probe_unavailable$"):
                    preparer.run_command(["git", "--version"], "probe")
        def finish(*args, **kwargs):
            kwargs["stdout"].write(b"X" * (8 * 1024 * 1024 + 1))
            return subprocess.CompletedProcess(args[0], 0)
        with patch.object(preparer.subprocess, "run", side_effect=finish):
            with self.assertRaisesRegex(preparer.PreparationError, "^probe_output_too_large$"):
                preparer.run_command(["git", "--version"], "probe")
        with patch.object(preparer.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaisesRegex(preparer.PreparationError, "^probe_failed$"):
                preparer.run_command(["git", "--version"], "probe")


if __name__ == "__main__":
    unittest.main()
