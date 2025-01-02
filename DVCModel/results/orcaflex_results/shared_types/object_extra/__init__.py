# External imports
from typing import Union

# Internal imports/Reexports
from .range_graph import *
from .time_history import *


ObjectExtra = Union[
    RangeGraphObjectExtra,
    TimeHistoryObjectExtra
]
