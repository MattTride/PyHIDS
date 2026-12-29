"""Shared sliding window for authentication and privilege events."""
from bisect import bisect_right
from datetime import datetime, timedelta


def first_window(times: list[datetime], seconds: int, threshold: int) -> list[datetime]:
    """Sort a local group and return its first inclusive burst, including ties."""
    times.sort()
    if seconds < 0 or threshold < 1:
        raise ValueError("Expected a non-negative window and a positive threshold")
    width = timedelta(seconds=seconds)
    left = 0
    for right, end in enumerate(times):
        while end - times[left] > width:
            left += 1
        if right - left + 1 >= threshold:
            return times[left:bisect_right(times, end, right)]
    return []
