"""Summarize decoded LaunchServices registration events from one verified boot."""
from collections import defaultdict
import re
from statistics import median
import struct


STAGES = {
    "registering app bundle": "start",
    "building bundle record for app": "build",
    "registered bundle status = success": "bundle_success",
    "registered app bundle": "end",
}
APPLE_BUNDLE = re.compile(r"com\.apple\.[a-z0-9_-]+(?:\.[a-z0-9_-]+)*", re.IGNORECASE | re.ASCII)
BOOT_ID = re.compile(r"(?:[a-f0-9]{32}|[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12})",
                     re.ASCII | re.IGNORECASE)
SETUP = "com.apple.purplebuddy"
INCOMPLETE_SETUP = "buddy running: no (buddy pid: 0, setup complete: no)"
FAST_PATH = "taking platform fast path for key"
GIVE_UP = "giving up waiting for match"
WIFI_SEQUENCE = (FAST_PATH, FAST_PATH, GIVE_UP, "no access to",
                 "failed to copy the syscfgdict ", "could not get wifi address")


def parse_b2l_timesync(data):
    """Return each boot's own (continuous ticks, wall ns) anchors on this board."""
    header = struct.Struct("<HHI16sIIqII")
    sync = struct.Struct("<IIQqII")
    if not 0 < len(data) <= 4096:
        raise ValueError("unexpected timesync length")
    clocks = {}
    anchors = []
    offset = 0
    while offset < len(data):
        if data[offset:offset + 2] == b"\xb0\xbb":
            if len(data) - offset < header.size or len(clocks) >= 16:
                raise ValueError("invalid boot header")
            _, size, _, key, num, den, wall, _, _ = header.unpack_from(data, offset)
            identity = key.hex().upper()
            if size != header.size or (num, den) != (500, 13) or not any(key) or identity in clocks:
                raise ValueError("unexpected or repeated boot identity/timebase")
            anchors = clocks[identity] = [(0, wall)]
            offset += header.size
        else:
            if not anchors or len(data) - offset < sync.size:
                raise ValueError("unbound or truncated timesync record")
            tag, _, ticks, wall, _, _ = sync.unpack_from(data, offset)
            if tag != 0x207354 or ticks <= anchors[-1][0]:
                raise ValueError("invalid or unordered timesync record")
            anchors.append((ticks, wall))
            offset += sync.size
    if any(len(group) < 2 for group in clocks.values()):
        raise ValueError("boot has no sync record")
    return clocks


def registration_overlap(windows, pairs):
    """Intersect two sorted, nonoverlapping timelines, counting each second once."""
    before = after = 0.0
    i = j = 0
    while i < len(windows) and j < len(pairs):
        start, give_up, end = windows[i]
        registration_start, registration_end = pairs[j]
        left, right = max(start, registration_start), min(end, registration_end)
        before += max(0, min(right, give_up) - left)
        after += max(0, right - max(left, give_up))
        if end <= registration_end:
            i += 1
        else:
            j += 1
    return {"fast_path_to_give_up": round(before, 6), "give_up_to_wifi_error": round(after, 6)}


def wifi_brackets(by_pid, setup_start, setup_end, registration_pairs):
    """Measure gaps between saved messages, not the duration of a blocking call."""
    windows = []
    errors = 0
    for pid, observations in by_pid.items():
        errors += sum(signature == WIFI_SEQUENCE[-1] for _, signature, _ in observations)
        if type(pid) is not int or pid <= 0 or any(when is None for when, _, _ in observations):
            continue  # An unordered marker could belong inside any candidate window for this PID.
        ordered = sorted(observations, key=lambda row: row[0])
        for index, (_, signature, caller) in enumerate(ordered):
            if signature != WIFI_SEQUENCE[-1]:
                continue
            group = ordered[max(0, index + 1 - len(WIFI_SEQUENCE)):index + 1]
            if tuple(stage for _, stage, _ in group) != WIFI_SEQUENCE:
                continue
            if any(type(thread) is not int or thread <= 0 for _, _, thread in group):
                continue
            # The match notification is asynchronous. All five caller-side
            # messages must agree on their thread; do not join across PIDs.
            caller_threads = {thread for _, stage, thread in group if stage != GIVE_UP}
            if caller_threads != {caller} or group[2][2] == caller:
                continue
            if all(left[0] < right[0] for left, right in zip(group, group[1:])):
                windows.append((group[1][0], group[2][0], group[-1][0]))

    def intervals(values):
        if not values:
            return None
        return {key: round(fn(values), 6) for key, fn in
                (("min", min), ("median", median), ("max", max), ("sum", sum))}

    windows.sort()
    disjoint = all(a[2] <= b[0] for a, b in zip(windows, windows[1:]))
    return {
        "wifi_errors": errors, "timed_sequences": len(windows),
        "nonoverlapping": disjoint if len(windows) > 1 else None,
        "within_registration_seconds": (registration_overlap(windows, registration_pairs)
                                        if windows and disjoint and registration_pairs else None),
        "fast_path_to_give_up_seconds": intervals([give_up - start for start, give_up, end in windows]),
        "give_up_to_wifi_error_seconds": intervals([end - give_up for start, give_up, end in windows]),
        "setup_brackets_seconds": [[round(t, 6) for t in window] for window in windows
                                   if setup_start is not None and setup_end is not None
                                   and setup_start <= window[0] and window[-1] <= setup_end],
    }


def summarize_registrations(rows, *, lsd_uuid, migrator_uuid, backboard_uuid=None):
    """Consume (decoded row, continuous seconds or None); return only aggregates and Setup times."""
    lsd_uuid, migrator_uuid = (uuid.replace("-", "").upper() for uuid in (lsd_uuid, migrator_uuid))
    actors = [lsd_uuid, migrator_uuid]
    if backboard_uuid is not None:
        backboard_uuid = backboard_uuid.replace("-", "").upper()
        actors.append(backboard_uuid)
    if len(set(actors)) != len(actors) or not all(re.fullmatch(r"[0-9A-F]{32}", u) for u in actors):
        raise ValueError("distinct executable identities required")
    stages = {name: defaultdict(set) for name in STAGES.values()}
    waits = set()
    holds = {}
    wifi = defaultdict(set)
    untimed = 0
    boots = set()
    for row, when in rows:
        identity = None
        if "boot_uuid" in row:
            value = row["boot_uuid"]
            if not isinstance(value, str) or not BOOT_ID.fullmatch(value):
                raise ValueError("invalid event boot identity")
            identity = value.replace("-", "").upper()
            if identity == "0" * 32:
                raise ValueError("empty event boot identity")
        boots.add(identity)
        if len(boots) > 1:
            raise ValueError("separate registration events by boot before timing them")
        actor = row["process_uuid"].replace("-", "").upper()
        if actor == backboard_uuid and INCOMPLETE_SETUP in row["message"].casefold():
            if holds.setdefault(row["time"], when) != when:
                raise ValueError("inconsistent time for BackBoard observation")
        if actor == migrator_uuid and "blocking on migration queue" in row["message"].casefold():
            waits.add(when)
        if actor != lsd_uuid:
            continue
        if row.get("library") == "/usr/lib/libMobileGestalt.dylib":
            message = row["message"].casefold()
            signature = next((stage for stage in WIFI_SEQUENCE if stage in message), None)
            if signature:
                wifi[row.get("pid")].add((when, signature, row.get("thread_id")))
        # 24B119 places the bundle before the slash and the action after the
        # last colon. raw_message is the enclosing log format, not this text.
        bundle, slash, detail = row["message"].partition("/")
        _, colon, action = detail.rpartition(":")
        stage = STAGES.get(action.strip().casefold())
        if slash and colon and stage and APPLE_BUNDLE.fullmatch(bundle):
            stages[stage][bundle.lower()].add(when)
            untimed += when is None

    def single(times):
        return next(iter(times)) if times and len(times) == 1 else None

    ends = stages["end"]
    pairs = []
    for bundle, times in stages["start"].items():
        start, end = single(times), single(ends.get(bundle))
        if start is not None and end is not None and start <= end:
            pairs.append((start, end))
    pairs.sort()
    disjoint = all(a[1] <= b[0] for a, b in zip(pairs, pairs[1:]))
    durations = [end - start for start, end in pairs]
    last_wait = max(waits) if waits and None not in waits else None

    def completed_after(cutoff):
        if cutoff is None or any(None in times for times in ends.values()):
            return None
        return sum(max(times) > cutoff for times in ends.values())

    ranges = {}
    for stage, bundles in stages.items():
        times = [t for observations in bundles.values() for t in observations if t is not None]
        ranges[stage] = [round(min(times), 6), round(max(times), 6)] if times else []
    result = {
        "distinct_bundles": {stage: len(bundles) for stage, bundles in stages.items()},
        "completion_sets_agree": stages["bundle_success"].keys() == ends.keys(),
        "ranges_seconds": ranges,
        "setup_seconds": {stage: sorted(round(t, 6) for t in bundles.get(SETUP, ()) if t is not None)
                          for stage, bundles in stages.items()},
        "untimed_rows": untimed,
        "timed_pairs": len(pairs),
        "pairs_nonoverlapping": disjoint if len(pairs) > 1 else None,
        "summed_pair_seconds": round(sum(durations), 6) if pairs else None,
        "median_pair_seconds": round(median(durations), 6) if pairs else None,
        "last_queue_wait_seconds": round(last_wait, 6) if last_wait is not None else None,
        "completed_after_last_queue_wait": completed_after(last_wait),
        "completed_after_setup": completed_after(single(ends.get(SETUP))),
        "wifi_lookup_brackets": wifi_brackets(wifi, single(stages["start"].get(SETUP)), single(ends.get(SETUP)),
                                              pairs if disjoint else []),
    }
    if backboard_uuid is not None:
        timed_holds = [t for t in holds.values() if t is not None]
        end_times = {t for times in ends.values() for t in times}
        last_end = max(end_times) if end_times and None not in end_times else None

        def holds_after(cutoff):
            if cutoff is None or len(timed_holds) != len(holds):
                return None
            return sum(t > cutoff for t in timed_holds)

        result["setup_holds"] = {"observed": len(holds), "untimed": len(holds) - len(timed_holds),
                                 "last_timed_seconds": round(max(timed_holds), 6) if timed_holds else None,
                                 "after_setup_end": holds_after(single(ends.get(SETUP))),
                                 "after_last_end": holds_after(last_end)}
    return result
