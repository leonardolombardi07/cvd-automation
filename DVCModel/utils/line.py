# External imports
import OrcFxAPI  # type: ignore
from typing import List, cast, Literal


LineType = Literal['AN', 'PO', 'UEH']

POSSIBLE_LINE_NAMES: List[LineType] = ['AN', 'PO', 'UEH']


def get_line(model: OrcFxAPI.Model) -> OrcFxAPI.OrcaFlexLineObject:
    for line_name in POSSIBLE_LINE_NAMES:
        try:
            return cast(
                OrcFxAPI.OrcaFlexLineObject,
                model[line_name]
            )

        except:
            continue

    raise ValueError(
        f"No valid line found in the model. We were assumming that you have a line named with one of these names: {POSSIBLE_LINE_NAMES}. If you didn't rename your line but still couldn't find its name on this list of names given, please ask to include the name of your line in the code."
    )


def get_line_type(line: OrcFxAPI.OrcaFlexLineObject) -> LineType:
    return cast(LineType, line.Name)


def adjust_line_length(line: OrcFxAPI.OrcaFlexLineObject, new_length: float) -> None:
    current_line_length = line.CumulativeLength[-1]

    biggest_length_section_index = _get_section_with_biggest_length_index(
        line=line
    )

    current_biggest_section_length = line.Length[biggest_length_section_index]

    # If negative, payout means we are "collecting" (recolhendo, in pt-br) the line
    payout = new_length - current_line_length

    if current_biggest_section_length + payout < 0:
        # LLO: HEADS UP: if for some reason the biggest section length is negative,
        # we explicitly raise an error. This should be very rare, as I never experienced
        # a situation where I needed to reduce the line length so much that the biggest
        # section length became negative.
        # If we find this is actually a problem in practice, we should find a way to,
        # if the biggest section length is negative, reduce the length of the biggest section
        # to 0 and then reduce the length of the other sections proportionally
        # One must be careful with this tough, because this can mess up with the meshing
        # of the line. So, to implement it, we need to be able to delete/create/recreate
        # sections with the proper meshing.
        raise ValueError(
            f'''New length would make the biggest section length negative. 
            Current biggest section length: {current_biggest_section_length}. Payout: {payout}.'''
        )

    line.Length[biggest_length_section_index] = current_biggest_section_length + payout


def _get_section_with_biggest_length_index(line: OrcFxAPI.OrcaFlexLineObject) -> int:
    return list(line.Length).index(
        max(line.Length)
    )
