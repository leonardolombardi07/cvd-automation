# External imports
from typing import List, Tuple, Union, Literal
from typing_extensions import TypedDict, NotRequired

# Internal imports
from .shared import Number


ConfigurationBuoyPosition = Union[
    int,  # Single grab buoy
    Tuple[int, int],  # Double grab buoy
]

ConfigurationBuoy = Tuple[
    ConfigurationBuoyPosition,
    Number,  # submerged_mass
]

ConfigurationBuoySubmergedMassMatchStrategy = Literal[
    'exact',
    'nearest',
]


ConfigurationDeadweight = Tuple[
    int,  # position
    Number,  # mass
]

ConfigurationDeadweightMassMatchStrategy = Literal[
    'exact',
    'nearest',
]


class Configuration(TypedDict):
    buoys: List[ConfigurationBuoy]
    deadweights: List[ConfigurationDeadweight]
    humpback_start: NotRequired[Number]
