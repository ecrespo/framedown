"""Run Playwright's sync API in a fresh thread (it refuses to nest in one thread)."""

import threading
from collections.abc import Callable


def in_thread[T](fn: Callable[[], T]) -> T:
    result: list[T] = []
    error: list[BaseException] = []

    def target() -> None:
        try:
            result.append(fn())
        except BaseException as exc:
            error.append(exc)

    thread = threading.Thread(target=target, name="framedown-render", daemon=True)
    thread.start()
    thread.join()
    if error:
        raise error[0]
    return result[0]
