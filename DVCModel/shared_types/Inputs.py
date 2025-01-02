# External imports
from typing import List, Literal, Union
from typing_extensions import TypedDict

# Internal imports
from .shared import Number

DocumentRevision = Union[str, None]
AnalysisType = Literal['CVD1a', 'CVD2a']


class ProjectData(TypedDict):
    analysis_id: str
    project_title: str
    technical_report_tag: Union[str, None]
    technical_report_rev: DocumentRevision


VesselName = Literal[
    'PLSV 550t',
    'Seven Cruzeiro',
    'Seven Rio',
    'Seven Sun',
    'Seven Waves',
    'Seven Seas',
]


class AnalysisData(TypedDict):
    analysis_type: AnalysisType
    vessel_buoys: VesselName
    vessel_to_issue_report: VesselName
    DPM: Number
    water_depth: Number  # m
    limiting_Hs: Union[Number, None]  # m


SeabedProfileType = Literal[
    '0, 4, 8, 12m from flange',
    '0, 5, 10m from flange',
]


class VCMData(TypedDict):
    document_tag: str
    document_rev: DocumentRevision
    alpha: Number  # deg
    seabed_profile_type: SeabedProfileType
    A0: Number  # mm
    A45: Number  # mm
    A810: Number  # mm
    A12: Union[Number, None]  # mm
    B: Number  # mm
    C: Number  # mm
    D: Number  # mm
    E: Number  # mm
    F: Number  # mm
    G: Number  # mm
    H: Union[Number, None]  # mm
    weight_in_water: Number  # kgf
    weight_in_air: Number  # kgf


InstallationCondition = Literal[
    'Flooded Bore',
    'Empty Bore',
    'full of hydraulic fluid',
    'Other',
]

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


LineType = Literal['UEH', 'PO', 'AN']


class LineInputs(TypedDict):
    document_tag: str
    document_rev: DocumentRevision
    type: LineType
    manufacturer: LineManufacturer
    internal_diameter: Union[Number, None]  # m
    outside_diameter: Number  # m
    weight_in_air_empty: Number  # kgf
    weight_in_air_full: Union[Number, None]  # kgf
    weight_in_water_empty: Number  # kgf
    weight_in_water_full: Union[Number, None]  # kgf
    bending_stiffness: Number  # kN.m2
    axial_stiffness: Number  # kN
    content_density: Union[Number, None]  # kgf/m3
    installation_condition: InstallationCondition


class BendingRestrictorInputs(TypedDict):
    document_tag: str
    document_rev: DocumentRevision
    outside_diameter: Number  # m
    weight_in_air: Number  # kgf
    weight_in_water: Number  # kgf
    total_free_length: Number  # m
    locking_bending_radius: Number  # m
    dry_annulus_bending_moment_at_locking_bending_radius: Number  # kN.m
    flooded_annulus_bending_moment_at_locking_bending_radius: Number  # kN.m


class EndFittingInputs(TypedDict):
    document_tag: str
    document_rev: DocumentRevision
    weight_in_air: Number  # kgf
    weight_in_water: Number  # kgf
    length: Number  # m
    outside_diameter: Number  # m


class AdapterInputs(TypedDict):
    document_tag: str
    document_rev: DocumentRevision
    weight_in_air: Number  # kgf
    weight_in_water: Number  # kgf
    length: Number  # m
    outside_diameter: Number  # m


class BendingStiffnessHysteresisData(TypedDict):
    curvature: List[Number]  # 1/m
    bending_moment: List[Number]  # kN.m


class BendingStiffnessInputs(TypedDict):
    dry_annulus: BendingStiffnessHysteresisData
    flooded_annulus: BendingStiffnessHysteresisData


class ValidationCriteria(TypedDict):
    # VCM
    # flange values in kN, might be None for UEH
    max_vcm_rotation_2_angle: Number  # deg
    max_vcm_flange_tension_force: Union[Number, None]
    max_vcm_flange_shear_force: Union[Number, None]
    max_vcm_flange_bending_moment: Union[Number, None]

    # Line
    line_minimum_bending_radius: Number  # m
    min_line_vertical_seabed_clearance: Number  # m

    # Bending restrictor
    # We might not have a bending restrictor
    max_bending_restrictor_bending_moment: Union[Number, None]  # kN.m
    max_bending_restrictor_bending_moment_percentage: Number  # %
    max_bending_restrictor_shear_force: Union[Number, None]  # kN
    bending_restrictor_end_position: Union[Number, None]
    """This could be inferred from the bending restrictor data, but it's better to have it here."""

    # Buoys
    min_distance_between_buoy_positions: Number  # m
    max_buoys_submerged_mass_per_position: Number  # Kgf
    min_distance_between_buoys_and_vcm_flange: int  # m
    min_distance_between_buoys_and_br_end: Number  # m
    max_number_of_buoys_per_position: int

    # Deadweights
    min_distance_between_deadweight_positions: Number  # m
    max_deadweights_mass_per_position: Number  # kg
    min_distance_between_deadweights_and_vcm_flange: Number  # m
    min_distance_between_deadweights_and_br_end: Number  # m

    # Humpback
    expected_distance_between_humpback_slings: Number  # m
    min_distance_between_humpback_and_br_end: Number  # m


class AvaliableBuoy(TypedDict):
    submerged_mass: Number  # kgf, e.g 114
    max_per_position: int


class AvaliableDeadweight(TypedDict):
    mass: Number  # te, e.g 0.12
    max_per_position: int


class Inputs(TypedDict):
    project: ProjectData
    analysis: AnalysisData
    VCM: VCMData
    line: LineInputs
    bending_restrictor: Union[BendingRestrictorInputs, None]
    end_fitting: EndFittingInputs
    adapter: Union[AdapterInputs, None]
    bending_stiffness: Union[BendingStiffnessInputs, None]
    validation_criteria: ValidationCriteria
    available_buoys: List[AvaliableBuoy]
    available_deadweights: List[AvaliableDeadweight]
