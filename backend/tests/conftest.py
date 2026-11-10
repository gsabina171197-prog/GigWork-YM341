import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.container import build_container  # noqa: E402
from app.seed import seed  # noqa: E402

# Pazartesi 9 Kasım 2026, 10:00 → seed'deki Çarşamba = 11 Kasım, Cumartesi = 14 Kasım
NOW = datetime(2026, 11, 9, 10, 0)


@pytest.fixture
def c():
    return build_container(now=NOW)


@pytest.fixture
def world(c):
    data = seed(c)
    data["c"] = c
    return data


def worker_by_name(world, name):
    return next(w for w in world["workers"] if w.full_name == name)
