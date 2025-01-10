# External imports
import OrcFxAPI  # type: ignore
import logging

# Internal imports
from ..utils import adjust_model_to_case
from ..shared_types import SeabedProfileType
from .adjust_model import adjust_model
from .convergence import (
    try_to_calculate_statics_until_convergence,
    DEFAULT_SECONDS_TO_ABORT_QUICK as DEFAULT_SECONDS_TO_ABORT_QUICK,
    DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK as DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK,
    DEFAULT_X_TO_MOVE_VCM_ON_QUICK as DEFAULT_X_TO_MOVE_VCM_ON_QUICK,
    DEFAULT_Z_BELOW_SEABED_AMOUNT_TO_MOVE_VCM_ON_QUICK as DEFAULT_Z_BELOW_SEABED_AMOUNT_TO_MOVE_VCM_ON_QUICK,
)
from .vcm_verticalization import *  # noqa


logger = logging.getLogger(__name__)


def run_statics(
    model: OrcFxAPI.Model,
    expected_VCM_A0: float,
    seabed_profile_type: SeabedProfileType,
):
    logger.info('RUNNING STATIC SIMULATION...')  # uppercase to grab attention

    adjust_model_to_case(
        model=model,
        target_case='static',
    )

    try_to_calculate_statics_until_convergence(
        model=model,
    )

    adjust_model(
        model=model,
        expected_VCM_A0=expected_VCM_A0,
        seabed_profile_type=seabed_profile_type,
    )
