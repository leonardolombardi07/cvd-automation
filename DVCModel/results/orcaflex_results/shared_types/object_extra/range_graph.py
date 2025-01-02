# External imports
from typing import Union, Literal
from typing_extensions import TypedDict, NotRequired


RangeGraphObjectExtra = Union[
    'GeneralRangeGraphObjectExtra',
    'EnvironmentRangeGraphObjectExtra',
    'VesselRangeGraphObjectExtra',
    'Buoy6DRangeGraphObjectExtra',
    'Buoy3DRangeGraphObjectExtra',
    'WinchRangeGraphObjectExtra',
    'LinkRangeGraphObjectExtra',
    'ShapeRangeGraphObjectExtra',
    'ConstraintRangeGraphObjectExtra',
    'TurbineRangeGraphObjectExtra',
    'LineRangeGraphObjectExtra',
]


Number = Union[int, float]

# General
GeneralRangeGraphObjectExtra = Literal[None]

# Environment
EnvironmentRangeGraphObjectExtra = Literal[None]

# Vessel
VesselRangeGraphObjectExtra = Literal[None]

# Buoy6D
Buoy6DRangeGraphObjectExtra = Literal[None]


# Buoy3D
Buoy3DRangeGraphObjectExtra = Literal[None]

# Winch
WinchRangeGraphObjectExtra = Literal[None]

# Link
LinkRangeGraphObjectExtra = Literal[None]

# Shape
ShapeRangeGraphObjectExtra = Literal[None]

# Constraint
ConstraintRangeGraphObjectExtra = Literal[None]

# Turbine


class TurbineRangeGraphObjectExtra(TypedDict):
    blade_index: int
    """Index of the blade to extract results from."""

    clearance_line_name: NotRequired[str]
    """Name of the clearance line to extract results from."""

    arc_length: NotRequired[float]
    """Arc length to extract the result from."""


# Line


class LineThetaRangeGraphObjectExtra(TypedDict):
    theta: Number
    """Angle of the object to extract results from."""


RadialPosition = Literal['Inner', 'Outer', 'Mid']


class LineThetaAndRadialPositionRangeGraphObjectExtra(
    LineThetaRangeGraphObjectExtra
):
    radial_position: RadialPosition
    """Radial position of the object to extract results from."""


LineRangeGraphObjectExtra = Union[
    LineThetaRangeGraphObjectExtra,
    LineThetaAndRadialPositionRangeGraphObjectExtra,
]
