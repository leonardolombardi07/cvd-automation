# External imports
import OrcFxAPI  # type: ignore
from typing import Union, TypedDict, Literal, List

# Internal imports
from .line import get_line


LineTypeName = Literal['AN_Connector', 'PO_Connector', 'UEH_Connector']


POSSIBLE_END_FITTING_LINE_TYPE_NAMES: List[LineTypeName] = [
    'AN_Connector',
    'PO_Connector',
    'UEH_Connector',
]


class EndFittingData(TypedDict):
    line_type_name: LineTypeName
    start_section: int
    end_section: int
    start_arc_length: float
    end_arc_length: float
    length: float


def get_end_fitting_data(model: OrcFxAPI.Model) -> EndFittingData:
    end_fitting_line_type_name = _get_end_fitting_line_type_name(model=model)
    line = get_line(model=model)

    section: Union[None, int] = None
    for i, line_type in enumerate(line.LineType):
        if line_type == end_fitting_line_type_name:
            section = i + 1
            break

    if section is None:
        raise ValueError(
            f"No valid end fitting line found in the model. We were assumming that you have a line type named with one of these names: {POSSIBLE_END_FITTING_LINE_TYPE_NAMES}. If you didn't rename your line type but still couldn't find its name on this list of names given, please ask to include the name of your line type in the code."
        )

    section_index = section - 1
    prev_section_index = section_index - 1
    return {
        'line_type_name': end_fitting_line_type_name,
        'start_section': section,
        'end_section': section,
        # TODO: handle CVD 2a here
        'start_arc_length': line.CumulativeLength[prev_section_index],
        'end_arc_length': line.CumulativeLength[section_index],
        'length': line.Length[section_index],
    }


def _get_end_fitting_line_type_name(model: OrcFxAPI.Model) -> LineTypeName:
    for obj in model.objects:
        if obj.Name in POSSIBLE_END_FITTING_LINE_TYPE_NAMES:
            return obj.Name

    raise ValueError(
        f"No valid end fitting line type found in the model. We were assumming that you have a line type named with one of these names: {POSSIBLE_END_FITTING_LINE_TYPE_NAMES}. If you didn't rename your line type but still couldn't find its name on this list of names given, please ask to include the name of your line type in the code."
    )
