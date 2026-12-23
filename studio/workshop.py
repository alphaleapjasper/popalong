"""Keeps a list of every toy there is to make."""
from __future__ import annotations

from typing import Callable

from clay import Model

TOYS: dict[str, Callable[[], Model]] = {}


def toy(make: Callable[[], Model]) -> Callable[[], Model]:
    """Marks a function that sculpts one model. Its name, with dashes for underscores, is the name of the file."""
    TOYS[make.__name__.replace("_", "-").strip("-")] = make
    return make
