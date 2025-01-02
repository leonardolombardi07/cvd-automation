# External imports
from typing import Any, cast
import os

# Internal imports
from utils.orcaflex import OrcaflexModel
from .shared_types import ModelData, AnalysisType
from shared_types import ConfigurationNumber
from .line import get_line, get_line_type
from .line_type import get_line_types
from .case import get_model_case
from .bending_restrictor import get_bending_restrictor
from .deadweight import get_used_deadweights, get_avaliable_deadweights
from .buoy import get_used_buoys, get_avaliable_buoys
from .humpback import safe_get_humpback_sling, safe_get_humpback_link
from .variable_data import get_bending_stiffness_data
from .tags import get_parsed_model_general_tags
from .seabed import is_dredging, get_seabed_profile_type

# Reexports
from .line import adjust_line_length  # type: ignore
from .humpback import adjust_humpback_link_length  # type: ignore
from .case import adjust_model_to_case  # type: ignore
from .annulus import (
    adjust_annulus_condition,
    get_annulus_condition,
    get_model_annulus_condition,
)  # type: ignore


def get_model_data(model: OrcaflexModel, OrcFxAPI: Any) -> ModelData:
    line = get_line(model)
    line_type = get_line_type(line=line)
    return {
        'OrcFxAPI': OrcFxAPI,
        'model': model,
        'analysis_type': _get_model_analysis_type(model=model),
        'case': get_model_case(line=line),
        'config_number': _get_config_number(model=model),
        'line': line,
        'line_type': line_type,
        'annulus_condition': get_model_annulus_condition(
            model=model, OrcFxAPI=OrcFxAPI
        ),
        'line_types': get_line_types(
            model=model, line_type=line_type, OrcFxAPI=OrcFxAPI
        ),
        'vcm_link': model['VCMLink'],
        'humbpack_sling_A': safe_get_humpback_sling(
            model=model, object_name='HumpbackSlingA'
        ),
        'humpback_sling_B': safe_get_humpback_sling(
            model=model, object_name='HumpbackSlingB'
        ),
        'humpback_link': safe_get_humpback_link(
            model=model, object_name='HumpbackLink'
        ),
        'vcm': model['VCM'],
        'bending_restrictor': get_bending_restrictor(
            model=model,
            line=line,
        ),
        'used_deadweights': get_used_deadweights(model=model, line=line),
        'avaliable_deadweights': get_avaliable_deadweights(model=model),
        'used_buoys': get_used_buoys(model=model, OrcFxAPI=OrcFxAPI),
        'avaliable_buoys': get_avaliable_buoys(model=model, OrcFxAPI=OrcFxAPI),
        'bending_stiffness': get_bending_stiffness_data(
            model=model, line_type=line_type, OrcFxAPI=OrcFxAPI
        ),
        'is_dredging': is_dredging(model=model),
        'seabed_profile_type': get_seabed_profile_type(model=model),
        'parsed_model_general_tags': get_parsed_model_general_tags(model=model),
    }


def _get_config_number(model: OrcaflexModel) -> ConfigurationNumber:
    modelFileName = model.latestFileName
    # modelFileName = "C:\\Users\\S7U04466\\OneDrive - Subsea7\\Desktop\\Learning\\Development\\CVD PCA\\data\\CVD1 UEH [0713]\\CA-ANA-CVD1-550T-0713_CVD1a_C1_pos1.sim"
    # modelFileName is a bit misleading, it is actually the full path to the model file

    # basename = CA-ANA-{analysis_type}-{vessel}-{analysis_id}_{analysis_type}_{configuration}_{case}
    basename = os.path.basename(modelFileName)

    # first_part = ['CA', 'ANA', 'CVD2', '550T']
    _first_part = basename.split('-')[0:-1]

    # second_part = ['0724', 'CVD2a', 'C1', 'pos1.sim']
    second_part = basename.split('-')[-1].split('_')

    config_number = int(second_part[2][1])

    return cast(ConfigurationNumber, config_number)


def _get_model_analysis_type(model: OrcaflexModel) -> AnalysisType:
    humpback_sling_a = safe_get_humpback_sling(
        model=model, object_name='HumpbackSlingA'
    )
    if humpback_sling_a is None:
        return 'CVD1a'
    else:
        return 'CVD2a'


def adjust_length(model_data: ModelData, new_length: float) -> None:
    analysis_type = model_data['analysis_type']

    line = model_data['line']
    humpback_link = model_data['humpback_link']

    if analysis_type == 'CVD1a':
        adjust_line_length(line=line, new_length=new_length)

    elif analysis_type == 'CVD2a' and humpback_link is not None:
        adjust_humpback_link_length(
            humpback_link=humpback_link, new_length=new_length
        )

    else:
        raise ValueError('Invalid analysis_type or humpback_link is None')
