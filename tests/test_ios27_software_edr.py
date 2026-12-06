import plistlib
from pathlib import Path
import runpy
import unittest


ROOT = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(ROOT / "scripts/ios27-software-edr.py"))
derive = module["derive"]
EdrConfigError = module["EdrConfigError"]

JOB_PATH = "/System/Library/LaunchDaemons/com.apple.backboardd.plist"
EDR_SERVICE = "com.apple.libEDR.Notification"


class SoftwareEdrConfigTests(unittest.TestCase):
    def job(self):
        return {
            "Label": "com.apple.backboardd",
            "RunAtLoad": True,
            "KeepAlive": True,
            "MachServices": {"com.apple.unrelated": {"HideUntilCheckIn": True}, EDR_SERVICE: True},
        }

    def cache(self, job, **other):
        return plistlib.dumps({
            "LaunchDaemons": {JOB_PATH: job, **other},
            "LaunchAgents": {},
            "Other": ["unchanged", 7],
        }, fmt=plistlib.FMT_BINARY)

    def test_only_the_named_endpoint_is_removed_from_both_same_length_files(self):
        job = self.job()
        other = {"unrelated-job": {"Label": "com.apple.unrelated-job", "RunAtLoad": False}}
        cache = self.cache(job, **other)
        for fmt in (plistlib.FMT_XML, plistlib.FMT_BINARY):
            with self.subTest(format=fmt):
                physical = plistlib.dumps(job, fmt=fmt)
                derived_job, derived_cache = derive(physical, cache)
                self.assertEqual(len(derived_job), len(physical))
                self.assertEqual(len(derived_cache), len(cache))
                self.assertEqual(derived_job.startswith(b"bplist00"), physical.startswith(b"bplist00"))
                decoded_job = plistlib.loads(derived_job)
                decoded_cache = plistlib.loads(derived_cache)
                self.assertNotIn(EDR_SERVICE, decoded_job["MachServices"])
                self.assertEqual(decoded_job, decoded_cache["LaunchDaemons"][JOB_PATH])
                decoded_cache["LaunchDaemons"][JOB_PATH]["MachServices"][EDR_SERVICE] = True
                self.assertEqual(decoded_cache, plistlib.loads(cache))

    def test_mismatch_and_unmeasured_endpoint_registrations_refuse(self):
        job = self.job()
        cache = self.cache(job)
        with self.assertRaises(EdrConfigError):
            derive(plistlib.dumps({**job, "KeepAlive": False}), cache)
        for value in (False, 1, {"HideUntilCheckIn": True}):
            with self.subTest(value=value):
                job["MachServices"][EDR_SERVICE] = value
                with self.assertRaises(EdrConfigError):
                    derive(plistlib.dumps(job), self.cache(job))

    def test_numeric_value_does_not_match_a_boolean_job_field(self):
        job = self.job()
        with self.assertRaisesRegex(EdrConfigError, "physical_and_cached_backboardd_jobs_differ"):
            derive(plistlib.dumps({**job, "RunAtLoad": 1}), self.cache(job))

    def test_second_launchd_owner_is_not_silently_modified(self):
        job = self.job()
        other = {"other": {"Label": "com.apple.other", "MachServices": {EDR_SERVICE: True}}}
        with self.assertRaises(EdrConfigError):
            derive(plistlib.dumps(job), self.cache(job, **other))
