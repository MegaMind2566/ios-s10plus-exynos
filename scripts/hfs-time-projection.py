#!/usr/bin/env python3
"""Owner-selected exact sidecar / classic HFS seconds; never apply metadata."""

POLICY = "exact-sidecar-classic-hfs-seconds-v1"
EPOCH_DELTA = 2_082_844_800
NS_PER_SECOND = 1_000_000_000


class TimeProjectionError(ValueError):
    """Fixed errors only; never expose original timestamps or inode identities."""


def vector(values, lower, upper):
    if (not isinstance(values, (tuple, list)) or len(values) != 4
            or any(type(value) is not int or not lower <= value <= upper for value in values)):
        raise TimeProjectionError("hfs_time_integer_vector_refused")
    return list(values)


def project(raw_ns, *, policy=None):
    if type(policy) is not str or policy != POLICY:
        raise TimeProjectionError("hfs_time_explicit_policy_required")
    original = vector(raw_ns, 0, (1 << 64)-1)
    seconds, remainders = [], []
    for value in original:
        whole, fraction = divmod(value, NS_PER_SECOND)
        converted = whole + EPOCH_DELTA
        if converted > (1 << 32)-1:
            raise TimeProjectionError("hfs_time_classic_range_refused")
        seconds.append(converted)
        remainders.append(fraction)
    return {
        "policy": POLICY, "raw_ns": original, "hfs_seconds": seconds,
        "remainder_ns": remainders, "native_nanosecond_api": False,
    }


def reconstruct(hfs_seconds, remainder_ns):
    seconds = vector(hfs_seconds, EPOCH_DELTA, (1 << 32)-1)
    remainder = vector(remainder_ns, 0, NS_PER_SECOND-1)
    return [(value-EPOCH_DELTA)*NS_PER_SECOND+fraction for value, fraction in zip(seconds, remainder)]
