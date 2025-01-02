# Internal imports
from utils.orcaflex import OrcaflexObject
from .shared_types import ModelData, Case


def get_model_case(line: OrcaflexObject) -> Case:
    if line.EndBConnection == 'Fixed':
        return 'dynamic_heave_up'
    else:
        return 'static'


def adjust_model_to_case(model_data: ModelData, target_case: Case):
    line = model_data['line']

    if target_case == 'static':
        line.EndBConnection = 'VCM'

    elif target_case == 'dynamic_heave_up':
        line.EndBConnection = 'Fixed'

    else:
        raise ValueError(f'Invalid case: {target_case}')

    # We need to explictly set this here, otherwise we will validate expecting a static model
    model_data['case'] = target_case
