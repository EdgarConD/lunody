"""What the app is listening to now and what waits for its turn, so that the home screen can show it on any device."""
import secrets
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Condition


class Dropped(Exception):
    """The person took it out before its turn came."""


class Work:
    """Finding chords takes all the processor, so only one song does it at a time and the others wait in line."""

    def __init__(self):
        self.tasks: list[dict] = []
        self.line: list[dict] = []
        self.changed = Condition()

    @contextmanager
    def listed(self, kind: str, status: str = "working", **more) -> Iterator[dict]:
        """Shows a task for as long as it lasts."""
        task = {"id": secrets.token_hex(6), "kind": kind, "status": status, "song": None, **more}
        with self.changed:
            self.tasks.append(task)
        try:
            yield task
        finally:
            with self.changed:
                self.tasks.remove(task)
                if task in self.line:
                    self.line.remove(task)
                self.changed.notify_all()

    def turn(self, task: dict) -> None:
        """Waits until the ones that came before are finished."""
        with self.changed:
            self.line.append(task)
            task["status"] = "waiting"
            self.changed.wait_for(lambda: self.line[0] is task or task["status"] == "dropped")
            if task["status"] == "dropped":
                raise Dropped
            task["status"] = "working"

    def drop(self, task_id: str) -> bool:
        """Takes out one that has not started."""
        with self.changed:
            for task in self.line:
                if task["id"] == task_id and task["status"] == "waiting":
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
