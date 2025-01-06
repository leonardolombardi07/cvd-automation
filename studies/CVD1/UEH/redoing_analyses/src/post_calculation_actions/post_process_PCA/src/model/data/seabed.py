# External imports
import math

# Internal imports
from utils.orcaflex import OrcaflexModel
from .shared_types import SeabedProfileType


def is_dredging(model: OrcaflexModel) -> bool:
    profile_len = len(model.environment.SeabedProfileDistanceFromSeabedOrigin)
    return bool(profile_len > 6)


def get_seabed_profile_type(model: OrcaflexModel) -> SeabedProfileType:
    seabed_x = model.environment.SeabedProfileDistanceFromSeabedOrigin

    if len(seabed_x) > 6:
        return None

    if len(seabed_x) != 6:
        raise ValueError(
            f'Expected 6 points in the seabed profile, but got {len(seabed_x)} points.'
        )

    vcm_flange_x = seabed_x[4]
    before_vcm_flange_x = seabed_x[3]

    diff = vcm_flange_x - before_vcm_flange_x
    if math.isclose(
        diff,
        5.0,
        abs_tol=0.1,
    ):
        return '0, 5, 10m from flange'

    elif math.isclose(
        diff,
        4.0,
        abs_tol=0.1,
    ):
        return '0, 4, 8, 12m from flange'

    else:
        raise ValueError(
            f'Unexpected difference between the 4th and 5th points in the seabed profile: {diff}. Expected something close to 4 or 5 meters.'
        )
