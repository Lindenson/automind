"""B10 (spec 018 T305): turn and follow-up tasks of many chats are held while they run and dropped when they end."""

from __future__ import annotations

import asyncio

from automind.chat.dialog.runner import ChatRunner


class _Runner(ChatRunner):
    def __init__(self) -> None:  # no graph or ports: only the follow-up registry is under test
        self._follow_ups = set()
        self.release = asyncio.Event()
        self.done: list[str] = []

    async def _report_saved(self, chat_id: str, lang: str | None) -> None:
        await self.release.wait()
        self.done.append(chat_id)


async def test_every_follow_up_is_held_until_it_ends() -> None:
    r = _Runner()
    chats = [f"chat-{i}" for i in range(50)]
    for chat in chats:
        r._report_saved_later(chat, "ru")
    assert len(r._follow_ups) == 50  # one shared slot kept only the last task
    r.release.set()
    await asyncio.gather(*list(r._follow_ups))
    await asyncio.sleep(0)  # done callbacks run on the next loop step
    assert sorted(r.done) == sorted(chats)
    assert r._follow_ups == set()


async def test_a_failed_follow_up_leaves_the_registry() -> None:
    class _Failing(_Runner):
        async def _report_saved(self, chat_id: str, lang: str | None) -> None:
            raise RuntimeError("boom")

    r = _Failing()
    r._report_saved_later("chat-x", None)
    (task,) = r._follow_ups
    await asyncio.gather(task, return_exceptions=True)
    await asyncio.sleep(0)
    assert r._follow_ups == set()


async def test_a_finished_turn_leaves_the_task_registry_but_a_newer_one_stays() -> None:
    r = _Runner()
    r._tasks = {}
    gate = asyncio.Event()

    async def turn() -> object:
        await gate.wait()
        return None

    first = asyncio.create_task(turn())
    r._track("chat-a", first)  # type: ignore[arg-type]
    second = asyncio.create_task(turn())
    r._track("chat-a", second)  # type: ignore[arg-type]  # a new turn of the same chat replaced the first
    other = asyncio.create_task(turn())
    r._track("chat-b", other)  # type: ignore[arg-type]
    first.cancel()
    await asyncio.gather(first, return_exceptions=True)
    await asyncio.sleep(0)
    assert r._tasks == {"chat-a": second, "chat-b": other}
    gate.set()
    await asyncio.gather(second, other)
    await asyncio.sleep(0)
    assert r._tasks == {}
