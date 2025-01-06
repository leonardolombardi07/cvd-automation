# External imports
from typing import List

# Internal imports
from model.data import ModelData
from postprocessing.validations.shared_types import (
    Validation,
    ValidationFunction,
)
from .annulus import annulus_condition_validation
from .bending_restrictor import (
    bending_restrictor_bending_moment_percentage_validation,
    bending_restrictor_shear_force_validation,
)
from .buoy import (
    distance_between_buoy_grabs_validation,
    number_of_buoys_per_grab_validation,
    buoys_submerged_mass_per_grab_validation,
    distance_between_buoys_and_vcm_validation,
    distance_between_buoys_and_br_end_validation,
    get_buoy_grabs_min_distances_to_vcm_flange,
)
from .vcm import (
    vcm_EQSB_A0_validation,
    get_vcm_flange_loads_validations,
    vcm_rotation_2_angle_validation,
)
from .seabed import seabed_matches_expected_profile_validation
from .line import line_MBR_validation, line_distance_to_seabed_validation
from .deadweight import (
    distance_between_deadweights_and_br_end_validation,
    deadweights_weight_per_grab_validation,
    distance_between_deadweight_and_vcm_validation,
    distance_between_deadweight_grabs_validation,
    get_deadweight_grabs_distances_to_vcm_flange,
)
from .humpback import (
    distance_between_humpbacks_slings_validation,
    distance_between_humpback_and_br_end_validation,
)
from shared_types import ValidationCriteria
from utils.logger import get_logger

# Reexports
from .vcm import get_VCM_flange_position  # type: ignore
from .message import get_validations_as_human_readable_message  # type: ignore


logger = get_logger(name=__name__)


def validate_model(
    model_data: ModelData, criteria: ValidationCriteria
) -> List[Validation]:
    logger.debug('Validating model...')

    validation_functions: List[ValidationFunction] = [
        # Annulus
        annulus_condition_validation,
        # Line
        line_MBR_validation,
        line_distance_to_seabed_validation,
        # Bending restrictor
        bending_restrictor_bending_moment_percentage_validation,
        bending_restrictor_shear_force_validation,
        # Seabed
        seabed_matches_expected_profile_validation,
        # VCM
        vcm_EQSB_A0_validation,
    ]

    # Flange Loads
    if model_data['line_type'] != 'UEH':
        # Currently we don't check flange loads for UEH lines
        validation_functions.extend(
            [
                *get_vcm_flange_loads_validations(
                    model_data=model_data, criteria=criteria
                ),
            ]
        )

    # Static only validations
    if model_data['case'] == 'static':
        validation_functions.extend(
            [
                vcm_rotation_2_angle_validation,
            ]
        )

    # Deadweight validations
    if len(model_data['used_deadweights']) > 0:
        validation_functions.extend(
            [
                distance_between_deadweights_and_br_end_validation,
                deadweights_weight_per_grab_validation,
                distance_between_deadweight_and_vcm_validation,
            ]
        )

    if len(model_data['used_deadweights']) > 1:
        more_than_one_deadweight_grab = (
            len(
                get_deadweight_grabs_distances_to_vcm_flange(
                    model_data=model_data
                )
            )
            > 1
        )

        if more_than_one_deadweight_grab:
            validation_functions.extend(
                [
                    distance_between_deadweight_grabs_validation,
                ]
            )

    # Buoy validations
    if len(model_data['used_buoys']) > 0:
        validation_functions.extend(
            [
                buoys_submerged_mass_per_grab_validation,
                distance_between_buoys_and_vcm_validation,
                distance_between_buoys_and_br_end_validation,
            ]
        )

    if len(model_data['used_buoys']) > 1:
        validation_functions.extend(
            [
                number_of_buoys_per_grab_validation,
            ]
        )

        more_than_one_buoy_grab = (
            len(
                get_buoy_grabs_min_distances_to_vcm_flange(
                    model_data=model_data
                )
            )
            > 1
        )

        if more_than_one_buoy_grab:
            validation_functions.extend(
                [
                    distance_between_buoy_grabs_validation,
                ]
            )

    # CVD2 validations
    if model_data['analysis_type'] == 'CVD2a':
        # Humpback validations
        validation_functions.extend(
            [
                distance_between_humpbacks_slings_validation,
                distance_between_humpback_and_br_end_validation,
            ]
        )

    validations: List[Validation] = [
        validation_function(model_data, criteria)
        for validation_function in validation_functions
    ]

    return validations


def is_all_validations_valid(validations: List[Validation]) -> bool:
    return all([validation['is_valid'] for validation in validations])
