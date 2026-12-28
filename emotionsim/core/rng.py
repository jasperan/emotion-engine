"""The random numbers of one run.

Runs used to share Python's global generator with each other and with everything else in
the server, so the same seed could give another run. The engine now installs its own
generator for the duration of a step; code outside a step gets the global one.
"""
from __future__ import annotations

import random
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

_current: ContextVar[random.Random | None] = ContextVar("run_random", default=None)
_shared: random.Random = random._inst  # what random.random() and friends draw from


def run_random() -> random.Random:
    """The current run's generator."""
    return _current.get() or _shared


@contextmanager
def use(generator: random.Random | None) -> Iterator[None]:
    """Make *generator* the one ``run_random`` returns, here and in tasks started here."""
    token = _current.set(generator)
    try:
        yield
    finally:
        _current.reset(token)
