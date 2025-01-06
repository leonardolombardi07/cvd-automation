# Reexports
from .PostCalculationActionInfo import *

# External imports
from typing import TypedDict, Literal, Union

AnalysisType = Literal['CVD1a', 'CVD2a']

LineType = Literal['UEH', 'PO', 'AN']

LineManufacturer = Union[
    str,
    Literal[
        'Technip',
        'Wellstream',
        'NKT',
        'Oceaneering',
        'MFX do Brasil',
        'Prysmian',
    ],
]

AnnulusCondition = Union[
    Literal['Dry', 'Flooded'], None  # UEH lines have no annulus
]

ConfigurationNumber = Literal[1, 2, 3]


VesselName = Literal[
    'PLSV 550t',
    'Seven Cruzeiro',
    'Seven Rio',
    'Seven Sun',
    'Seven Waves',
    'Seven Seas',
]


ValidationCriteria = TypedDict(
    'ValidationCriteria',
    {
        # VCM
        'max_vcm_rotation_2_angle': float,  # deg
        'max_vcm_flange_tension_force': Union[float, None],  # kN
        'max_vcm_flange_shear_force': Union[float, None],  # kN
        'max_vcm_flange_bending_moment': Union[float, None],  # kN.m
        # Line
        'line_minimum_bending_radius': float,  # m
        'min_line_vertical_seabed_clearance': float,  # m
        'line_manufacturer': LineManufacturer,
        # Seabed
        'vcm_A0': float,  # m
        'vcm_A45': float,  # m
        'vcm_A810': float,  # m
        'vcm_A12': Union[float, None],  # m
        # Bending Restrictor
        'max_bending_restrictor_bending_moment': float,  # kN.m
        'max_bending_restrictor_bending_moment_percentage': float,  # %
        'max_bending_restrictor_shear_force': Union[float, None],  # kN
        'bending_restrictor_dry_annulus_bending_moment_at_locking_bending_radius': float,  # kN.m
        'bending_restrictor_flooded_annulus_bending_moment_at_locking_bending_radius': float,  # kN.m
        # Buoys
        'min_distance_between_buoy_grabs': float,  # m
        'max_number_of_buoys_per_grab': float,
        'max_buoys_submerged_mass_per_grab': float,  # Te
        'min_distance_between_buoys_and_vcm_flange': float,  # m
        'min_distance_between_buoys_and_br_end': float,  # m
        # Deadweights
        'max_deadweights_mass_per_grab': float,  # kg
        'min_distance_between_deadweight_grabs': float,  # m
        'min_distance_between_deadweights_and_vcm_flange': float,  # m
        'min_distance_between_deadweights_and_br_end': float,  # m
        # Humpback
        'expected_distance_between_humpback_slings': float,  # m
        'min_distance_between_humpback_and_br_end': float,  # m
    },
)
