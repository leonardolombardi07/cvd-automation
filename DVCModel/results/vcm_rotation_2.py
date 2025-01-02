# External imports
import OrcFxAPI  # type: ignore

# Internal imports
from ..utils import get_vcm
from .orcaflex_results import extract_time_history_result


def get_vcm_rotation_2(
    model: OrcFxAPI.Model,
) -> float:
    vcm = get_vcm(model=model)

    vcm_rotation_2_th = extract_time_history_result(
        model=model,
        result_to_extract={
            'type': 'TimeHistory',
            'object_name': vcm.Name,
            'variable_name': 'Rotation 2',
            'period': {
                'type': 'Static State'
            }
        }
    )

    return vcm_rotation_2_th['static_value']
