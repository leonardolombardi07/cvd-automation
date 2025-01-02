# External imports
from typing import Literal, Union, List
from typing_extensions import TypedDict, NotRequired

# Internal imports
from .period import Period
from .arclength_range import ArcLengthRange
from .object_extra import RangeGraphObjectExtra, TimeHistoryObjectExtra
from .variable_name import VariableName


ResultToExtract = Union[
    'RangeGraphResultToExtract',
    'TimeHistoryResultToExtract',
]

ExtractedResult = Union[
    'ExtractedRangeGraphResult',
    'ExtractedTimeHistoryResult',
]


class RangeGraphResultToExtract(TypedDict):
    type: Literal['RangeGraph']

    object_name: str
    '''Orcaflex object name.'''

    variable_name: VariableName
    '''Name of the Orcaflex result variable.'''

    period: NotRequired[Period]
    '''Period of the simulation to extract the result from.
    If not provided, the static result (if static simulation) or whole simulation is considered.
    '''

    object_extra: NotRequired[
        RangeGraphObjectExtra
    ]
    '''Extra information about the object to extract results from.'''

    arc_length_range: NotRequired[ArcLengthRange]
    '''Arc length range to extract the result from.'''

    storm_duration_hours: NotRequired[float]
    '''Duration of the storm in hours.'''


class TimeHistoryResultToExtract(TypedDict):
    type: Literal['TimeHistory']

    object_name: str
    '''Orcaflex object name.'''

    variable_name: VariableName
    '''Name of the Orcaflex result variable.'''

    period: NotRequired[Period]
    '''Period of the simulation to extract the result from.
    If not provided, the static result (if static simulation) or whole simulation is considered.
    '''

    object_extra: NotRequired[TimeHistoryObjectExtra]
    '''Extra information about the object to extract results from.'''


class ExtractedRangeGraphResult(TypedDict):
    arc_length: List[float]
    y_min: List[float]
    y_mean: List[float]
    y_max: List[float]
    y_static: List[float]


class ExtractedTimeHistoryResult(TypedDict):
    time: List[float]
    y: List[float]
    static_value: float
