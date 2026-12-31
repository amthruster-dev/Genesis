"""Registry of available Genesis modules."""

from __future__ import annotations

from genesis.modules import muffler

MODULES = {
    muffler.name: muffler,
}
