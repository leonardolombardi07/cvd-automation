# External imports
from typing import Literal, Union
from typing_extensions import TypedDict


Number = Union[int, float]


class WholeSimulationPeriod(TypedDict):
    type: Literal['Whole Simulation']


class LatestWavePeriod(TypedDict):
    type: Literal['Latest Wave']


class StaticStatePeriod(TypedDict):
    type: Literal['Static State']


class SpecifiedPeriod(TypedDict):
    type: Literal['Specified Period']
    from_time: Number
    to_time: Number


class BuildUpPeriod(TypedDict):
    type: Literal['Build Up']


class StagePeriod(TypedDict):
    type: Literal['Stage']
    stage_number: int


Period = Union[
    WholeSimulationPeriod,
    LatestWavePeriod,
    StaticStatePeriod,
    SpecifiedPeriod,
    BuildUpPeriod,
    StagePeriod,
]
