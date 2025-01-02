# External imports
import OrcFxAPI  # type: ignore
import logging

# Internal imports
from ..convergence import try_to_calculate_statics_until_convergence
from ...utils import (
    adjust_VCM_A0,
    adjust_seabed,
)
from ...shared_types import SeabedProfileType


logger = logging.getLogger(name=__name__)


def adjust_model(
    model: OrcFxAPI.Model,
    expected_VCM_A0: float,
    seabed_profile_type: SeabedProfileType,
):
    '''Make all the necessary adjustments of the CVD statics model before running
    the dynamics simulation.

    Notes:
    - When we refer to 'VCM A0', we mean the distance of the VCM flange to the soil,
    inputed on the spreadsheet as 'A' on 0 meters.
    '''

    logger.info(
        'Adjusting static model...')

    adjust_VCM_A0(
        model=model,
        expected_VCM_A0=expected_VCM_A0,
    )
    try_to_calculate_statics_until_convergence(model=model)

    adjust_seabed(
        model=model,
        seabed_profile_type=seabed_profile_type,
    )
    try_to_calculate_statics_until_convergence(model=model)
