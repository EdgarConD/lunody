"""What the app is listening to now and what waits for its turn, so that the home screen can show it on any device and cancel it."""
import os
import secrets
from collections import deque
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from threading import Condition


class Dropped(Exception):
    """The person cancelled it."""


# What this thread is doing, for `breathe`.
doing: ContextVar[dict | None] = ContextVar("doing", default=None)


def breathe() -> None:
    """The slow parts call this every second or so. If the person cancelled the task, it ends there."""
    task = doing.get()
    if task and task["status"] == "dropped":
        raise Dropped


MOST = 6  # pieces of a song at once: more need more memory and are no faster, not even with twelve threads


def side_by_side(listen: Callable, pieces: Iterable) -> Iterator:
    """Listens to several pieces of a song at once, and gives what was found in order.

    A network that shares out each step among the cores spends much of its time waiting for the slowest of them, so it is faster to
    give a whole piece to each core."""
    count, going = min(MOST, os.cpu_count() or 1), deque()
    with ThreadPoolExecutor(count) as cores:
        try:
            for piece in pieces:
                if len(going) > count:
                    yield going.popleft().result()
                breathe()
                going.append(cores.submit(copy_context().run, listen, piece))
            while going:
                breathe()
                yield going.popleft().result()
        finally:
            for piece in going:
                piece.cancel()


class Work:
    """Listening takes all the processor, so only one song of each kind does it at a time and the others wait in line."""

    def __init__(self):
        self.tasks: list[dict] = []
        self.lines: dict[str, list[dict]] = {}
        self.changed = Condition()

    @contextmanager
    def listed(self, kind: str, status: str = "working", **more) -> Iterator[dict]:
        """Shows a task for as long as it lasts."""
        task = {"id": secrets.token_hex(6), "kind": kind, "status": status, "song": None, **more}
        with self.changed:
            self.tasks.append(task)
        before = doing.set(task)
        try:
            yield task
        finally:
            doing.reset(before)
            with self.changed:
                self.tasks.remove(task)
                if task in self.lines.get(task["kind"], []):
                    self.lines[task["kind"]].remove(task)
                self.changed.notify_all()

    def turn(self, task: dict, soon: bool = False) -> None:
        """Waits until the ones that came before are finished, or only the one that is going on if it has to be `soon`."""
        with self.changed:
            breathe()
            line = self.lines.setdefault(task["kind"], [])
            line.insert(1 if soon else len(line), task)
            task["status"] = "waiting"
            self.changed.wait_for(lambda: line[0] is task or task["status"] == "dropped")
            breathe()
            task["status"] = "working"

    def hurry(self, song_id: str, kind: str) -> None:
        """Someone is looking at this song, so it goes right after the one that is being listened to."""
        with self.changed:
            line = self.lines.get(kind, [])
            for task in line[2:]:
                if task["song"] == song_id:
                    line.remove(task)
                    line.insert(1, task)

    def settle(self, task: dict) -> None:
        """Before saving what was found: from here on it cannot be cancelled."""
        with self.changed:
            breathe()
            task["settled"] = True

    def drop(self, task_id: str) -> bool:
        """Cancels a task, also one that has started. False if it was too late."""
        with self.changed:
            for task in self.tasks:
                if task["id"] == task_id and task["status"] != "dropped" and not task.get("settled"):
                    task["status"] = "dropped"
                    self.changed.notify_all()
                    return True
        return False

    def now(self) -> list[dict]:
        with self.changed:
            return [dict(task) for task in self.tasks if task["status"] != "dropped"]

    def rehearing(self) -> set[str]:
        """The songs whose chords are being found again, or wait for it."""
        return {task["song"] for task in self.now() if task["kind"] == "chords" and task["song"]}
