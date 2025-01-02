# External imports
import OrcFxAPI  # type: ignore

# Internal imports
from ..shared_types import AnalysisType
from ..utils import (
    get_line,
    safe_get_humpback_sling,
)
from .orcaflex_results import (
    extract_range_graph_result,
    extract_time_history_result,
)


def get_line_min_vertical_seabed_clearance(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
) -> float:
    line_vertical_seabed_clearance_rg = extract_range_graph_result(
        model=model,
        result_to_extract={
            'type': 'RangeGraph',
            'object_name': get_line(model=model).Name,
            'variable_name': 'Vertical seabed clearance',
        },
    )

    if analysis_type == 'CVD1a':
        return min(line_vertical_seabed_clearance_rg['y_static'])

    line = get_line(model=model)

    humpback_sling_B = safe_get_humpback_sling(
        model=model,
        object_name='HumpbackSlingB',
    )

    line_x_rg = extract_range_graph_result(
        model=model,
        result_to_extract={
            'type': 'RangeGraph',
            'object_name': get_line(model=model).Name,
            'variable_name': 'X',
        },
    )
    if humpback_sling_B is None:
        raise ValueError(
            'HumpbackSlingB not found. This is unexpected, as this is supposed to be a CVD2a analysis.'
        )

    humpback_middle_X_th = extract_time_history_result(
        model=model,
        result_to_extract={
            'type': 'TimeHistory',
            'object_name': humpback_sling_B.Name,
            'variable_name': 'End B X',
        },
    )

    humpback_middle_X = humpback_middle_X_th['static_value']

    # Find the closest corresponding arclength for given X
    humpback_middle_arclength = line_x_rg['arc_length'][
        line_x_rg['y_static'].index(
            min(line_x_rg['y_static'], key=lambda x: abs(x - humpback_middle_X))
        )
    ]
    vcm_flange_arclength = 0

    line_between_vcm_and_humpback_middle_vertical_seabed_clearance_rg = (
        extract_range_graph_result(
            model=model,
            result_to_extract={
                'type': 'RangeGraph',
                'object_name': line.Name,
                'variable_name': 'Vertical seabed clearance',
                'arc_length_range': {
                    'type': 'Specified Arclengths',
                    'from_arc': vcm_flange_arclength,
                    'to_arc': humpback_middle_arclength,
                },
            },
        )
    )

    return min(
        line_between_vcm_and_humpback_middle_vertical_seabed_clearance_rg[
            'y_static'
        ]
    )
