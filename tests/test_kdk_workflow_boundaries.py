"""Lock the manual input-inspection job to its approved capabilities."""

import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class KdkWorkflowTests(unittest.TestCase):
    def test_exact_manual_free_runner_workflow_without_uploads_or_secrets(self):
        workflow = json.loads(
            (ROOT / ".github/workflows/kdk-inspection.yml").read_text(encoding="utf-8")
        )
        self.assertEqual(workflow, {
            "name": "KDK candidate authentication and inventory",
            "on": {"workflow_dispatch": {}},
            "permissions": {"contents": "read"},
            "jobs": {"inspect": {
                "runs-on": "xcode-27",
                "timeout-minutes": 20,
                "env": {
                    "DEVELOPER_DIR": "/Applications/Xcode_27.1.app/Contents/Developer",
                    "PYTHONDONTWRITEBYTECODE": "1",
                },
                "steps": [
                    {
                        "name": "Checkout this run's source (checkout v7.0.1)",
                        "uses": "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",
                        "timeout-minutes": 2,
                        "with": {
                            "ref": "${{ github.sha }}", "persist-credentials": False,
                            "fetch-depth": 1, "fetch-tags": False, "submodules": False,
                            "lfs": False, "show-progress": False, "clean": False,
                            "set-safe-directory": False,
                        },
                    },
                    {
                        "name": "Run offline project regressions",
                        "run": "python3 -m unittest discover -s tests -v",
                        "timeout-minutes": 2,
                    },
                    {
                        "name": "Inspect pinned KDK without installation",
                        "run": 'python3 scripts/inspect-kdk.py --output "$RUNNER_TEMP/kdk-inspection"',
                        "timeout-minutes": 15,
                    },
                ],
            }},
        })


if __name__ == "__main__":
    unittest.main()
