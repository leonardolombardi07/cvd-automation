# External imports
from typing import Union, Literal

Number = Union[int, float]


AnalysisType = Literal['CVD1a', 'CVD2a']

LineType = Literal['UEH', 'PO', 'AN']

DocumentRevision = Union[str, None]

AnnulusCondition = Union[
    Literal['Dry', 'Flooded'],
    None  # UEH lines have no annulus
]

ConfigurationNumber = Literal[1, 2, 3]

VesselName = Literal[
    'PLSV 550t',
    'Seven Cruzeiro',
    'Seven Rio',
    'Seven Sun',
    'Seven Waves',
    'Seven Seas',
]
