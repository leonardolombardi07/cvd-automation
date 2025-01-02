# External imports
import OrcFxAPI  # type: ignore
import logging

# Internal imports
from ..shared_types import SeabedProfileType
from .vcm import get_VCM_flange_position
from .dredging import is_dredging

logger = logging.getLogger(name=__name__)


def adjust_seabed(
    model: OrcFxAPI.Model, seabed_profile_type: SeabedProfileType
):
    logger.info('Adjusting seabed...')

    VCM_flange_x: float = get_VCM_flange_position(model=model)[0]

    if is_dredging(model=model):
        # TODO: adapt this function to handle dredging
        logger.warning(
            'Model identified as being dredged. Dredging is not yet implemented. Seabed will not be adjusted.'
        )
        return

    if seabed_profile_type == '0, 4, 8, 12m from flange':
        new_seabed_profile = [
            VCM_flange_x - 60,
            VCM_flange_x - 12,
            VCM_flange_x - 8,
            VCM_flange_x - 4,
            VCM_flange_x,
            VCM_flange_x + 5,
        ]

    else:
        # '0, 5, 10m from flange'
        new_seabed_profile = [
            VCM_flange_x - 60,
            VCM_flange_x - 50,
            VCM_flange_x - 10,
            VCM_flange_x - 5,
            VCM_flange_x,
            VCM_flange_x + 5,
        ]

    old_seabed_profile = list(
        model.environment.SeabedProfileDistanceFromSeabedOrigin
    )
    model.environment.SeabedProfileDistanceFromSeabedOrigin = new_seabed_profile
    logger.debug(
        f"""Seabed profile adjusted from 
                    {old_seabed_profile}
                    to
                    {new_seabed_profile}"""
    )
