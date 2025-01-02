# External imports
from typing import cast, List

# Internal imports
from model.data import ModelData
from .shared_types import Validation
from .vcm import get_VCM_flange_position
from shared_types import ValidationCriteria


SEABED_MATCHES_EXPECTED_PROFILE_TOLERANCE = 0.1


def seabed_matches_expected_profile_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    if model_data['is_dredging']:
        return {
            'name': 'seabed_matches_expected_profile',
            'type': 'exact',
            'unit': 'm',
            'value': None,
            'expected_value': None,
            'tolerance': SEABED_MATCHES_EXPECTED_PROFILE_TOLERANCE,
            'is_valid': False,
        }

    environment = model_data['model'].environment
    VCM_flange_x: float = get_VCM_flange_position(model_data=model_data)[0]

    current_profile_x = list(
        environment.SeabedProfileDistanceFromSeabedOrigin
    )  # Need to convert to list to be JSON serializable
    current_profile_x = cast(List[float], current_profile_x)

    current_profile_z = list(environment.SeabedProfileZ)
    current_profile_z = cast(List[float], current_profile_z)

    current_profile = list(zip(current_profile_x, current_profile_z))

    water_depth = environment.WaterDepth
    A0 = criteria['vcm_A0']

    if model_data['seabed_profile_type'] == '0, 5, 10m from flange':
        A5 = criteria['vcm_A45']
        A10 = criteria['vcm_A810']
        z_for_A10 = -water_depth - (A10 - A0)
        seabed_profile = [
            (-60.0, z_for_A10),
            (-50.0, z_for_A10),
            (-10.0, z_for_A10),
            (-5.0, -water_depth - (A5 - A0)),
            (0.0, -water_depth),  # VCM Flange
            (5.0, -water_depth),
        ]

    elif model_data['seabed_profile_type'] == '0, 4, 8, 12m from flange':
        A4 = criteria['vcm_A45']
        A8 = criteria['vcm_A810']
        A12 = cast(float, criteria['vcm_A12'])
        Z_FOR_A12 = -water_depth - (A12 - A0)
        seabed_profile = [
            (-60.0, Z_FOR_A12),
            (-12.0, Z_FOR_A12),
            (-8.0, -water_depth - (A8 - A0)),
            (-4.0, -water_depth - (A4 - A0)),
            (0.0, -water_depth),  # VCM Flange
            (5.0, -water_depth),
        ]

    else:
        raise ValueError(
            f"Invalid seabed profile type: {model_data['seabed_profile_type']}"
        )

    expected_profile = [(x + VCM_flange_x, z) for x, z in seabed_profile]

    is_valid = True
    for (x, z), (expected_x, expected_z) in zip(
        current_profile, expected_profile
    ):
        # TODO: do some linear interpolation to match the expected profile even on dredged areas

        if abs(x - expected_x) > SEABED_MATCHES_EXPECTED_PROFILE_TOLERANCE:
            is_valid = False
            break

        if abs(z - expected_z) > SEABED_MATCHES_EXPECTED_PROFILE_TOLERANCE:
            is_valid = False
            break

    return {
        'name': 'seabed_matches_expected_profile',
        'type': 'exact',
        'unit': 'm',
        'value': current_profile,
        'expected_value': expected_profile,
        'tolerance': SEABED_MATCHES_EXPECTED_PROFILE_TOLERANCE,
        'is_valid': bool(is_valid),
    }
