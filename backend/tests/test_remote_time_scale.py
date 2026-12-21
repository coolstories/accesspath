"""A remote browser's time limits are scaled by its measured round trip; a local browser's are not."""
import asyncio

from accesspath.orchestrator import REMOTE_SCALE_MAX, remote_time_scale


class _Page:
    def __init__(self, delay: float, fail: bool = False) -> None:
        self.delay, self.fail = delay, fail

    async def evaluate(self, js: str):
        if self.fail:
            raise RuntimeError("target closed")
        await asyncio.sleep(self.delay)
        return 0


def test_fast_page_is_barely_scaled():
    scale, rtt = asyncio.run(remote_time_scale(_Page(0.0)))
    assert 1.0 <= scale < 1.2 and rtt < 4


def test_slow_round_trip_scales_to_the_cap():
    scale, rtt = asyncio.run(remote_time_scale(_Page(0.05)))
    assert rtt >= 45 and scale == REMOTE_SCALE_MAX


def test_page_that_does_not_answer_gets_the_cap():
    scale, _ = asyncio.run(remote_time_scale(_Page(0.0, fail=True)))
    assert scale == REMOTE_SCALE_MAX


def test_scale_never_exceeds_cap():
    scale, _ = asyncio.run(remote_time_scale(_Page(0.2)))
    assert scale == REMOTE_SCALE_MAX
