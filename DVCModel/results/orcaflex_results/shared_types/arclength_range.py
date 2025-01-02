# External imports
from typing import TypedDict, Literal, Union


Number = Union[int, float]


class ArcLengthRangeAsSpecifiedArclengths(TypedDict):
    type: Literal['Specified Arclengths']

    from_arc: Number
    '''OrcFxAPI.arSpecifiedArclengths(from_arc, ...)'''

    to_arc: Number
    '''OrcFxAPI.arSpecifiedArclengths(..., to_arc)'''


class ArcLengthRangeAsSpecifiedSections(TypedDict):
    type: Literal['Specified Sections']

    from_section: int
    '''OrcFxAPI.arSpecifiedSections(from_section, ...)'''

    to_section: int
    '''OrcFxAPI.arSpecifiedSections(..., to_section)'''


ArcLengthRange = Union[
    ArcLengthRangeAsSpecifiedArclengths,
    ArcLengthRangeAsSpecifiedSections
]
