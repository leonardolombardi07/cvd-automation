# ruff: noqa: F403

# External imports
from typing import Union

# Internal imports/Reexports
from .range_graph import *
from .time_history import *

from .range_graph import RangeGraphObjectExtra
from .time_history import TimeHistoryObjectExtra

ObjectExtra = Union[RangeGraphObjectExtra, TimeHistoryObjectExtra]
