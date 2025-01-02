# External imports
from typing import List, cast

# Internal imports
from utils.orcaflex import OrcaflexModel, OrcaflexObject
from .shared_types import LineType


POSSIBLE_LINE_NAMES: List[LineType] = ['AN', 'PO', 'UEH']


def get_line(model: OrcaflexModel) -> OrcaflexObject:
    for line_name in POSSIBLE_LINE_NAMES:
        try:
            return model[line_name]
        except:
            continue

    raise ValueError(
        f"No valid line found in the model. We were assumming that you have a line named with one of these names: {POSSIBLE_LINE_NAMES}. If you didn't rename your line but still couldn't find its name on this list of names given, please ask to include the name of your line in the code.")


def get_line_type(line: OrcaflexObject) -> LineType:
    return cast(LineType, line.Name)


def adjust_line_length(line: OrcaflexObject, new_length: float) -> None:
    def _get_section_with_biggest_length_index(line: OrcaflexObject) -> int:
        return list(line.Length).index(
            max(line.Length)
        )

    # HEADS UP: this way, the biggest section length could be smaller than 0
    # if its current length is small or the target length is small
    # TODO: we need to fix this somehow

    current_line_length = line.CumulativeLength[-1]

    line.Length[_get_section_with_biggest_length_index(
        line=line
    )] += (
        new_length - current_line_length
    )
