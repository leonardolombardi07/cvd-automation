# External imports
import OrcFxAPI  # type: ignore
import logging

# Internal imports
from ..utils import adjust_model_to_case
from ..shared_types import AnalysisType, SeabedProfileType
from .adjust_model import adjust_model
from .convergence import try_to_calculate_statics_until_convergence
from .vcm_verticalization import (
    calculate_statics_until_vcm_verticalization,
    VerticalizationResult as VerticalizationResult,
    VerticalizationResultStatus as VerticalizationResultStatus,
    ALL_VERTICALIZATION_RESULT_STATUS as ALL_VERTICALIZATION_RESULT_STATUS,
)


logger = logging.getLogger(__name__)


def verticalize(
    model: OrcFxAPI.Model,
    expected_VCM_A0: float,
    max_vcm_rotation_2_angle: float,
    min_line_vertical_seabed_clearance: float,
    analysis_type: AnalysisType,
    seabed_profile_type: SeabedProfileType,
):
    logger.info('VERTICALIZING VCM...')  # uppercase to grab attention

    adjust_model_to_case(
        model=model,
        target_case='static',
    )

    return calculate_statics_until_vcm_verticalization(
        model=model,
        analysis_type=analysis_type,
        seabed_profile_type=seabed_profile_type,
        expected_VCM_A0=expected_VCM_A0,
        max_vcm_rotation_2_angle=max_vcm_rotation_2_angle,
        min_line_vertical_seabed_clearance=min_line_vertical_seabed_clearance,
    )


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
