# External imports
from typing import Any, Union

# Internal imports
from .shared_types import OrcaflexModel, OrcaflexObject, BendingRestrictor


POSSIBLE_BR_LINE_TYPE_NAMES = ['AN_Line&BR', 'PO_Line&BR', 'UEH_Line&BR']


def get_bending_restrictor(
    model: Any,
    line: OrcaflexObject,
) -> BendingRestrictor:
    br_line_type_name = _get_BR_line_type_name(model)

    section: Union[None, int] = None
    for i, line_type in enumerate(line.LineType):
        if line_type == br_line_type_name:
            section = i + 1
            break

    if section is None:
        raise ValueError(
            f"No valid section found in the model. We were assumming that you have a section with the line type named with one of these names: {br_line_type_name}. If you didn't rename your section but still couldn't find its name on this list of names given, please ask to include the name of your section in the code."
        )

    section_index = section - 1
    return {
        'line_type_name': br_line_type_name,
        'start_section': section,
        'end_section': section,
        'cumulative_length': line.CumulativeLength[section_index],
        'length': line.Length[section_index],
    }


def _get_BR_line_type_name(model: OrcaflexModel) -> str:
    for obj in model.objects:
        if obj.Name in POSSIBLE_BR_LINE_TYPE_NAMES:
            return obj.Name

    raise ValueError(
        f"No valid BR line type found in the model. We were assumming that you have a line type named with one of these names: {POSSIBLE_BR_LINE_TYPE_NAMES}. If you didn't rename your line type but still couldn't find its name on this list of names given, please ask to include the name of your line type in the code."
    )
