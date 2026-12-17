"""Remote browser sessions are reused between isolated contexts (Notte limits session starts per hour)."""
import asyncio

import pytest

from accesspath.browser import session as S


class FakeContext:
    def __init__(self, browser):
        self.browser, self.pages, self.closed = browser, [], False

    async def close(self):
        self.closed = True


class FakeBrowser:
    def __init__(self, can_new_context=True):
        self.can_new_context, self.connected, self.contexts, self.closed = can_new_context, True, [], False

    def is_connected(self):
        return self.connected

    async def new_context(self, **kw):
        if not self.can_new_context:
            raise RuntimeError("not supported over CDP")
        c = FakeContext(self)
        self.contexts.append(c)
        return c

    async def close(self):
        self.closed = True


class FakeSession:
    stopped = 0

    async def stop(self):
        FakeSession.stopped += 1


def leased(browser):
    import time
    now = time.monotonic()
    return S._Leased(FakeSession(), browser, now, now)


def test_a_healthy_session_is_lent_again_and_stopped_at_the_end():
    async def go():
        pool = S.RemotePool()
        pool.new_context_ok = True
        e = leased(FakeBrowser())
        pool.give_back(e, healthy=True)
        assert pool.take() is e and pool.reused == 1
        pool.give_back(e, healthy=True)
        FakeSession.stopped = 0
        await pool.close_all()
        assert FakeSession.stopped == 1 and e.browser.closed and pool.idle == []
    asyncio.run(go())


@pytest.mark.parametrize("why", ["unhealthy", "disconnected", "old", "no_new_context"])
def test_a_session_that_cannot_isolate_the_next_run_is_never_lent(why):
    async def go():
        pool = S.RemotePool()
        pool.new_context_ok = why != "no_new_context"
        e = leased(FakeBrowser())
        if why == "disconnected":
            e.browser.connected = False
        if why == "old":
            e.started -= S.RemotePool.MAX_AGE_S + 1
        FakeSession.stopped = 0
        pool.give_back(e, healthy=why != "unhealthy")
        await asyncio.sleep(0)
        assert pool.take() is None
        await asyncio.sleep(0)
        assert FakeSession.stopped == 1
    asyncio.run(go())


def test_an_idle_session_past_its_idle_time_is_stopped_not_lent():
    async def go():
        pool = S.RemotePool()
        pool.new_context_ok = True
        e = leased(FakeBrowser())
        pool.give_back(e, healthy=True)
        e.last_used -= S.RemotePool.MAX_IDLE_S + 1
        FakeSession.stopped = 0
        assert pool.take() is None
        await asyncio.sleep(0)
        assert FakeSession.stopped == 1
    asyncio.run(go())
