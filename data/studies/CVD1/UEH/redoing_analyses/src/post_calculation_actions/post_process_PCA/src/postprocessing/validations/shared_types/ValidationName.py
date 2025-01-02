# External imports
from typing import Literal, Union

SharedStaticValidationName = Literal[
    "vcm_rotation_2_angle"
]

CVD2ValidationName = Literal[
    "distance_between_humpback_slings",
    "distance_between_humpback_and_br_end",
]

SharedValidationName = Union[
    SharedStaticValidationName,
    Literal[
        # Annulus
        "annulus_condition",

        # Line
        "line_MBR",
        "line_distance_to_seabed",

        # Bending Restrictor
        "bending_restrictor_shear_force",
        "bending_restrictor_bending_moment_percentage",

        # VCM
        "vcm_flange_tension_force",
        "vcm_flange_shear_force",
        "vcm_flange_bending_moment",
        "vcm_EQSB_A0",

        # Deadweights
        "distance_between_deadweight_grabs",
        "deadweights_weight_per_grab",
        "distance_between_deadweight_and_vcm",
        "distance_between_deadweights_and_br_end",

        # Buoys
        "distance_between_buoy_grabs",
        "number_of_buoys_per_grab",
        "buoys_submerged_mass_per_grab",
        "distance_between_buoys_and_vcm",
        "distance_between_buoys_and_br_end",

        # Seabed
        "seabed_matches_expected_profile",
    ]
]

ValidationName = Union[
    SharedValidationName,
    CVD2ValidationName
]
