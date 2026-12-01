"""Fail closed if the metadata workflow gains an unapproved capability."""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WorkflowBoundaryTests(unittest.TestCase):
    def setUp(self):
        # JSON-compatible YAML keeps structural checks standard-library-only.
        self.workflow = json.loads(
            (ROOT / ".github/workflows/macos-preflight.yml").read_text(encoding="utf-8")
        )
        self.job = self.workflow["jobs"]["metadata"]

    def test_only_manual_trigger_and_read_permission(self):
        self.assertEqual(set(self.workflow), {"name", "on", "permissions", "jobs"})
        self.assertEqual(self.workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})

    def test_one_standard_runner_job_with_fixed_environment(self):
        self.assertEqual(set(self.workflow["jobs"]), {"metadata"})
        self.assertEqual(set(self.job), {
            "runs-on", "timeout-minutes", "env", "steps"
        })
        self.assertEqual(self.job["runs-on"], "xcode-27")
        self.assertEqual(self.job["timeout-minutes"], 5)
        self.assertEqual(self.job["env"], {
            "DEVELOPER_DIR": "/Applications/Xcode_27.1.app/Contents/Developer",
            "PYTHONDONTWRITEBYTECODE": "1",
        })

    def test_only_checkout_action_no_credentials_submodules_or_lfs(self):
        checkout = self.job["steps"][0]
        self.assertEqual(set(checkout), {"name", "uses", "with", "timeout-minutes"})
        self.assertEqual(
            checkout["uses"], "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1"
        )
        self.assertEqual(checkout["timeout-minutes"], 2)
        self.assertEqual(checkout["with"], {
            "ref": "${{ github.sha }}",
            "persist-credentials": False,
            "fetch-depth": 1,
            "fetch-tags": False,
            "submodules": False,
            "lfs": False,
            "show-progress": False,
            "clean": False,
            "set-safe-directory": False,
        })

    def test_only_project_tests_then_metadata_without_failure_bypass(self):
        self.assertEqual(self.job["steps"][1:], [
            {
                "name": "Run collector and workflow regression tests",
                "run": "python3 -m unittest discover -s tests -v",
                "timeout-minutes": 1,
            },
            {
                "name": "Collect sanitized host metadata only",
                "run": "python3 scripts/macos-preflight.py",
                "timeout-minutes": 2,
            },
        ])

    def test_linter_label_extension_is_exact_without_ignored_checks(self):
        config = json.loads(
            (ROOT / ".github/actionlint.yaml").read_text(encoding="utf-8")
        )
        self.assertEqual(config, {"self-hosted-runner": {"labels": ["xcode-27"]}})


if __name__ == "__main__":
    unittest.main()
