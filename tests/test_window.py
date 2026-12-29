from datetime import datetime, timedelta
from random import Random

from pyhids.window import first_window


def test_window_matches_exhaustive_search_with_ties_and_unsorted_input():
    rng = Random(42)
    for _ in range(250):
        times = [datetime(2026, 1, 1) + timedelta(seconds=rng.randrange(30))
                 for _ in range(rng.randrange(45))]
        seconds, threshold = rng.randrange(8), rng.randrange(1, 10)
        expected = []
        for end in sorted(times):
            group = sorted(t for t in times if end - timedelta(seconds=seconds) <= t <= end)
            if len(group) >= threshold:
                expected = group
                break
        assert first_window(times, seconds, threshold) == expected
