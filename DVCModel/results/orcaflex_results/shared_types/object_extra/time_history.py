# External imports
from typing import TypedDict, Union, Tuple, Literal
from typing_extensions import TypedDict, NotRequired


TimeHistoryObjectExtra = Union[
    'GeneralTimeHistoryObjectExtra',
    'EnvironmentTimeHistoryObjectExtra',
    'VesselTimeHistoryObjectExtra',
    'Buoy6DTimeHistoryObjectExtra',
    'Buoy3DTimeHistoryObjectExtra',
    'WinchTimeHistoryObjectExtra',
    'LinkTimeHistoryObjectExtra',
    'ShapeTimeHistoryObjectExtra',
    'ConstraintTimeHistoryObjectExtra',
    'TurbineTimeHistoryObjectExtra',
    'LineTimeHistoryObjectExtra',
]


Number = Union[int, float]


class PositionObjectExtra(TypedDict):
    position: Tuple[
        Number,  # X
        Number,  # Y
        Number,  # Z
    ]
    '''Position of the object to extract results from.'''


# General
GeneralTimeHistoryObjectExtra = Literal[None]

# Environment
EnvironmentTimeHistoryObjectExtra = Literal[None]


# Vessel
class VesselTimeHistoryObjectExtra(PositionObjectExtra):
    pass

# Buoy6D


class Buoy6DTimeHistoryObjectExtra(PositionObjectExtra):
    pass


# Buoy3D
Buoy3DTimeHistoryObjectExtra = Literal[None]

# Winch


class WinchTimeHistoryObjectExtra(PositionObjectExtra):
    connection_point: int


# Link
LinkTimeHistoryObjectExtra = Literal[None]

# Shape
ShapeTimeHistoryObjectExtra = Literal[None]


# Constraint
class ConstraintTimeHistoryObjectExtra(PositionObjectExtra):
    pass

# Turbine


class TurbineTimeHistoryObjectExtra(PositionObjectExtra):
    pass


# Line
class LineBaseObjectExtra(TypedDict):
    theta: NotRequired[Number]
    '''Angle of the object to extract results from.'''

    radial_position: NotRequired[
        Literal['Inner', 'Outer', 'Mid']
    ]
    '''Radial position of the object to extract results from.'''

    clearance_line_name: NotRequired[str]
    '''Name of the clearance line to extract results from.'''

    external_result_text: NotRequired[str]
    '''Text of the external result to extract results from.'''


LinePointNode = Literal['EndA', 'EndB', 'Touchdown']


class LineNodeObjectExtra(LineBaseObjectExtra):
    node: Union[
        int,
        LinePointNode,
    ]
    '''Node of the line to extract results from.'''


class LineArcLengthObjectExtra(LineBaseObjectExtra):
    arc_length: Number
    '''Arc length of the line to extract results from.'''


LineTimeHistoryObjectExtra = Union[
    LineNodeObjectExtra,
    LineArcLengthObjectExtra,
]
