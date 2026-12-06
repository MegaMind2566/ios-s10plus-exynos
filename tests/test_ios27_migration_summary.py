"""LaunchServices registration evidence; all events and identities are synthetic."""
import json
from pathlib import Path
import runpy
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
LS = "A" * 32
DM = "B" * 32
SETUP = "com.apple.purplebuddy"
START = "registering app bundle"
BUILD = "building bundle record for app"
BUNDLE_OK = "registered bundle status = success"
END = "registered app bundle"


def event(stage, when, bundle=SETUP, actor=LS):
    message = f"{bundle}/example a:b:{stage}"
    return {"process_uuid": actor, "raw_message": "%{public}@", "message": message}, when


def summarize(events, **actors):
    analyze = runpy.run_path(str(ROOT / "scripts/ios27-migration-summary.py"))
    return analyze["summarize_registrations"](events, lsd_uuid=LS, migrator_uuid=DM, **actors)


class TimesyncTests(unittest.TestCase):
    def header(self, key, wall, num=500):
        return struct.pack("<HHI16sIIqII", 0xbbb0, 48, 0, bytes.fromhex(key), num, 13, wall, 0, 0)

    def sync(self, ticks, wall):
        return struct.pack("<IIQqII", 0x207354, 0, ticks, wall, 0, 0)

    def parse(self, data):
        return runpy.run_path(str(ROOT / "scripts/ios27-migration-summary.py"))["parse_b2l_timesync"](data)

    def test_second_header_restarts_ticks_without_sharing_anchors(self):
        first = self.header(LS, 100) + self.sync(10, 340) + self.sync(20, 850)
        second = self.header(DM, 90) + self.sync(2, 170)
        self.assertEqual(self.parse(first + second),
                         {LS: [(0, 100), (10, 340), (20, 850)], DM: [(0, 90), (2, 170)]})

    def test_partial_unknown_duplicate_and_unanchored_groups_refused(self):
        head, sync = self.header(LS, 100), self.sync(10, 340)
        for data in (b"", sync, head, head + sync + head + sync, head + sync + sync,
                     head + sync[:-1], head + sync + b"bad!", head + self.sync(0, 1),
                     self.header(DM, 0, num=1) + sync, self.header("00" * 16, 0) + sync,
                     head + sync + self.header(DM, 200), bytes(4097)):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                self.parse(data)


class RegistrationTests(unittest.TestCase):
    def test_holds_strictly_after_registration_use_same_boot_and_distinct_native_events(self):
        bb = "C" * 32
        message = "Buddy running: NO (Buddy pid: 0, setup complete: NO)"
        before, equal, after, final = [
            ({"process_uuid": bb, "time": i, "message": message}, when)
            for i, when in enumerate((1, 2, 2.00000004, 5))
        ]
        rows = [final, event(END, 2), before, event(END, 4, "com.apple.example"),
                equal, after, final, ({**final[0], "process_uuid": DM}, 6),
                ({**final[0], "message": message.replace("pid: 0", "pid: 123")}, 7)]
        result = summarize(rows, backboard_uuid=bb)["setup_holds"]
        self.assertEqual(result, {"observed": 4, "untimed": 0, "last_timed_seconds": 5,
                                  "after_setup_end": 2, "after_last_end": 1})

    def test_missing_or_unordered_boundaries_are_not_zero_holds(self):
        bb = "C" * 32
        row = {"process_uuid": bb, "time": 100, "message": "Buddy running: NO (Buddy pid: 0, setup complete: NO)"}
        result = summarize([(row, 5)], backboard_uuid=bb)["setup_holds"]
        self.assertIsNone(result["after_setup_end"])
        self.assertIsNone(result["after_last_end"])
        result = summarize([(row, None), event(END, 2)], backboard_uuid=bb)["setup_holds"]
        self.assertEqual((result["observed"], result["untimed"]), (1, 1))
        self.assertIsNone(result["after_setup_end"])
        self.assertIsNone(result["after_last_end"])
        result = summarize([(row, 5), event(END, 2), event(END, None, "com.apple.example")],
                           backboard_uuid=bb)["setup_holds"]
        self.assertEqual(result["after_setup_end"], 1)
        self.assertIsNone(result["after_last_end"])
        with self.assertRaises(ValueError):
            summarize([], backboard_uuid=LS)

    def test_registration_must_not_join_different_or_partly_identified_boots(self):
        boot = "0123456789ABCDEF" * 2
        start, _ = event(START, 1)
        end, _ = event(END, 2)
        start["boot_uuid"] = boot
        end["boot_uuid"] = "01234567-89ab-cdef-0123-456789abcdef"
        self.assertEqual(summarize([(start, 1), (end, 2)])["timed_pairs"], 1)
        end_without_identity, _ = event(END, 2)
        for other in ({"boot_uuid": "1" * 32}, {}, {"boot_uuid": "garbled"},
                      {"boot_uuid": None}, {"boot_uuid": "0" * 32}, {"boot_uuid": boot + "-"}):
            last = {**end_without_identity, **other}
            for rows in ([(start, 1), (last, 2)], [(last, 2), (start, 1)]):
                with self.subTest(other=other), self.assertRaises(ValueError):
                    summarize(rows)

    def test_decoded_stages_join_by_bundle_across_unordered_slices(self):
        private_name = "com.apple.example-private"
        result = summarize([
            event(END, 32, private_name), event(BUNDLE_OK, 31, private_name),
            event(END, 18), event(BUILD, 14), event(START, 10), event(BUNDLE_OK, 17),
            event(END, 18), event(START, 25, private_name), event(BUILD, 26, private_name),
            ({"process_uuid": DM, "message": "Client (pid 10) blocking on migration queue"}, 24),
        ])
        self.assertEqual(result["distinct_bundles"], {"start": 2, "build": 2, "bundle_success": 2, "end": 2})
        self.assertTrue(result["completion_sets_agree"])
        self.assertEqual(result["setup_seconds"], {"start": [10], "build": [14], "bundle_success": [17], "end": [18]})
        self.assertEqual(result["timed_pairs"], 2)
        self.assertTrue(result["pairs_nonoverlapping"])
        self.assertEqual(result["summed_pair_seconds"], 15)
        self.assertEqual(result["completed_after_last_queue_wait"], 1)
        self.assertEqual(result["completed_after_setup"], 1)
        self.assertNotIn(private_name, json.dumps(result))

    def test_failure_foreign_actor_and_background_buddy_are_not_setup_success(self):
        result = summarize([
            event("registered bundle status = failure", 10), event(END, 12, actor=DM),
            event(BUNDLE_OK, 15, bundle=SETUP + ".budd"), event(END, 16, bundle="org.example.app"),
            ({"process_uuid": LS, "raw_message": START, "message": "unrelated"}, 20),
        ])
        self.assertEqual(result["distinct_bundles"], {"start": 0, "build": 0, "bundle_success": 1, "end": 0})
        self.assertFalse(result["completion_sets_agree"])
        self.assertFalse(any(result["setup_seconds"].values()))
        self.assertIsNone(result["completed_after_last_queue_wait"])
        self.assertIsNone(result["completed_after_setup"])

    def test_unresolved_clocks_and_repeated_or_reversed_stages_do_not_make_a_duration(self):
        result = summarize([
            event(START, 3), event(END, None),
            event(START, 6, "com.apple.two"), event(START, 9, "com.apple.two"),
            event(END, 12, "com.apple.two"),
            event(END, 8, "com.apple.three"), event(START, 10, "com.apple.three"),
        ])
        self.assertEqual(result["distinct_bundles"]["end"], 3)
        self.assertEqual(result["untimed_rows"], 1)
        self.assertEqual(result["timed_pairs"], 0)
        self.assertIsNone(result["summed_pair_seconds"])
        self.assertIsNone(result["pairs_nonoverlapping"])

    def test_overlapping_pairs_and_incompletely_timed_queue_are_not_serial_work(self):
        rows = [event(START, 1), event(END, 4), event(START, 2, "com.apple.two"), event(END, 5, "com.apple.two")]
        wait = {"process_uuid": DM, "message": "Client (pid 10) blocking on migration queue"}
        result = summarize([*rows, (wait, 3), (wait, None)])
        self.assertFalse(result["pairs_nonoverlapping"])
        self.assertIsNone(result["completed_after_last_queue_wait"])


class WifiTimingTests(unittest.TestCase):
    def sequence(self, times=(1, 2, 8, 8.5, 9, 10)):
        messages = ["taking platform fast path for key private-test-key"] * 2 + [
            "giving up waiting for match, runloop result is 3", "no access to test",
            "failed to copy the SysCfgDict example key with error: -1", "could not get wifi address"]
        return [({"process_uuid": LS, "pid": 42, "thread_id": 8 if index == 2 else 7,
                  "library": "/usr/lib/libMobileGestalt.dylib", "message": message}, when)
                for index, (message, when) in enumerate(zip(messages, times, strict=True))]

    def test_times_observed_bookends_across_two_threads_and_trace_slices(self):
        events = [event(START, 0), *self.sequence(), event(END, 20)]
        result = summarize(reversed(events))["wifi_lookup_brackets"]
        self.assertEqual(result["wifi_errors"], 1)
        self.assertEqual(result["timed_sequences"], 1)
        self.assertEqual(result["fast_path_to_give_up_seconds"]["sum"], 6)
        self.assertEqual(result["give_up_to_wifi_error_seconds"]["sum"], 2)
        self.assertEqual(result["setup_brackets_seconds"], [[2, 8, 10]])
        self.assertNotIn("private-test-key", json.dumps(result))

    def test_partial_ambiguous_or_unbound_sequences_do_not_make_a_duration(self):
        for defect in ("missing", "unknown-clock", "other-pid", "other-thread", "other-library", "other-image", "tie"):
            rows = self.sequence()
            if defect == "missing":
                del rows[1]
            elif defect == "unknown-clock":
                rows[2] = (rows[2][0], None)
            elif defect == "other-pid":
                rows[2][0]["pid"] += 1
            elif defect == "other-thread":
                rows[3][0]["thread_id"] += 4
            elif defect == "other-library":
                rows[2][0]["library"] = "/other/libMobileGestalt.dylib"
            elif defect == "other-image":
                rows[2][0]["process_uuid"] = DM
            else:
                rows[2] = (rows[2][0], rows[1][1])
            with self.subTest(defect=defect):
                result = summarize(rows)["wifi_lookup_brackets"]
                self.assertEqual(result["wifi_errors"], 1)
                self.assertEqual(result["timed_sequences"], 0)
                self.assertIsNone(result["fast_path_to_give_up_seconds"])

    def test_only_the_intersection_counts_toward_registration_wall_time(self):
        events = [*self.sequence(), event(START, 0), event(END, 3),
                  event(START, 7, "com.apple.two"), event(END, 9.5, "com.apple.two"),
                  event(START, 10, "com.apple.three"), event(END, 12, "com.apple.three")]
        overlap = summarize(reversed(events))["wifi_lookup_brackets"]["within_registration_seconds"]
        self.assertEqual(overlap, {"fast_path_to_give_up": 2, "give_up_to_wifi_error": 1.5})
        events.extend([event(START, 8, "com.apple.four"), event(END, 10, "com.apple.four")])
        self.assertIsNone(summarize(events)["wifi_lookup_brackets"]["within_registration_seconds"])

    def test_unknown_thread_or_pid_is_not_evidence_of_a_common_caller(self):
        for field in ("thread_id", "pid"):
            events = self.sequence()
            for row, _ in events:
                if field == "pid" or row["thread_id"] == 7:
                    row[field] = None
            with self.subTest(field=field):
                result = summarize(events)["wifi_lookup_brackets"]
                self.assertEqual(result["wifi_errors"], 1)
                self.assertEqual(result["timed_sequences"], 0)
