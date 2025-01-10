# External imports
from typing import (
    TypedDict,
    List,
    Union,
    Literal,
)


class SearchBounds(TypedDict):
    """Type definition for search bounds parameters"""

    min_length: float  # Minimum allowed line length
    max_length: float  # Maximum allowed line length
    min_angle: float  # Minimum allowed VCM angle
    max_angle: float  # Maximum allowed VCM angle
    min_clearance: float  # Minimum required seabed clearance


class ConvergedVerticalizationIteration(TypedDict):
    """Type definition for a converged iteration result"""

    converged: Literal[True]
    length: float
    angle: float
    clearance: float
    seconds_to_run: float


class NotConvergedVerticalizationIteration(TypedDict):
    """Type definition for a non-converged iteration result"""

    converged: Literal[False]
    length: float
    clearance: None
    angle: None
    seconds_to_run: float


VerticalizationIteration = Union[
    ConvergedVerticalizationIteration,
    NotConvergedVerticalizationIteration,
]

VerticalizationResultStatus = Literal[
    'success',
    'needs_dredging',
    'timeout',
]

ALL_VERTICALIZATION_RESULT_STATUS: List[VerticalizationResultStatus] = [
    'success',
    'needs_dredging',
    'timeout',
]


class VerticalizationResult(TypedDict):
    """Type definition for the complete verticalization result"""

    status: VerticalizationResultStatus
    seconds_to_run: float
    iterations: List[VerticalizationIteration]
