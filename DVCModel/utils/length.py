# External imports
import OrcFxAPI  # type: ignore

# Internal imports
from .analysis_type import get_analysis_type
from .humpback import safe_get_humpback_link, adjust_humpback_link_length
from .line import get_line, adjust_line_length


def adjust_length(model: OrcFxAPI.Model, new_length: float) -> None:
    """Adjust the length of:
    CVD1a: the line
    or
    CVD2a: the humpback winch/link
    """

    analysis_type = get_analysis_type(
        model=model,
    )

    humpback_link = safe_get_humpback_link(
        model=model,
    )

    if analysis_type == 'CVD1a':
        line = get_line(model=model)
        adjust_line_length(line=line, new_length=new_length)

    elif analysis_type == 'CVD2a' and humpback_link is not None:
        adjust_humpback_link_length(
            humpback_link=humpback_link,
            new_length=new_length,
        )

    else:
        raise ValueError('Invalid analysis_type or humpback_link is None')


def get_length(model: OrcFxAPI.Model) -> float:
    """Get the length of:
    CVD1a: the line
    or
    CVD2a: the humpback winch/link
    """

    analysis_type = get_analysis_type(
        model=model,
    )

    humpback_link = safe_get_humpback_link(
        model=model,
    )

    if analysis_type == 'CVD1a':
        line = get_line(model=model)
        return line.CumulativeLength[-1]

    elif analysis_type == 'CVD2a' and humpback_link is not None:
        return humpback_link.UnstretchedLength

    else:
        raise ValueError('Invalid analysis_type or humpback_link is None')
