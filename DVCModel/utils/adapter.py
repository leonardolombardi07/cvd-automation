# External imports
import OrcFxAPI  # type: ignore
from typing import Union, TypedDict, Literal, List

# Internal imports
from .line import get_line


LineTypeName = Literal['AN_Adapter', 'PO_Adapter', 'UEH_Adapter']


POSSIBLE_ADAPTER_LINE_TYPE_NAMES: List[LineTypeName] = [
    'AN_Adapter',
    'PO_Adapter',
    'UEH_Adapter',
]


class AdapterData(TypedDict):
    line_type_name: LineTypeName
    start_section: int
    end_section: int
    start_arc_length: float
    end_arc_length: float
    length: float


def get_adapter_data(model: OrcFxAPI.Model) -> Union[AdapterData, None]:
    adapter_line_type_name = _get_adapter_line_type_name(model=model)
    if adapter_line_type_name is None:
        return None

    line = get_line(model=model)

    section: Union[None, int] = None
    for i, line_type in enumerate(line.LineType):
        if line_type == adapter_line_type_name:
            section = i + 1
            break

    if section is None:
        raise ValueError(
            'Adapter line type section was not found in the model.'
        )

    section_index = section - 1
    prev_section_index = section_index - 1
    return {
        'line_type_name': adapter_line_type_name,
        'start_section': section,
        'end_section': section,
        'start_arc_length': line.CumulativeLength[prev_section_index],
        'end_arc_length': line.CumulativeLength[section_index],
        'length': line.Length[section_index],
    }


def _get_adapter_line_type_name(
    model: OrcFxAPI.Model,
) -> Union[LineTypeName, None]:
    for obj in model.objects:
        if obj.Name in POSSIBLE_ADAPTER_LINE_TYPE_NAMES:
            return obj.Name

    # This is a bit dangerous. If for some reason there's a adapter in the model
    # but this function doesn't find it, it will return None.
    # So we need to be ABSOLUTELY sure that we catch a adapter in the model, if any.
    return None
