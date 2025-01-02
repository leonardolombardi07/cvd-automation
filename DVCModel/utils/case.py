# External imports
import OrcFxAPI  # type: ignore
from typing import Literal

# Internal imports
from .line import get_line


Case = Literal['static', 'dynamic_heave_up']


def get_model_case(model: OrcFxAPI.Model) -> Case:
    line = get_line(model=model)

    if line.EndBConnection == 'Fixed':
        return 'dynamic_heave_up'
    else:
        return 'static'


def adjust_model_to_case(model: OrcFxAPI.Model, target_case: Case):
    line = get_line(model=model)

    if target_case == 'static':
        line.EndBConnection = 'VCM'

    elif target_case == 'dynamic_heave_up':
        line.EndBConnection = 'Fixed'

    else:
        raise ValueError(f'Invalid case: {target_case}')
