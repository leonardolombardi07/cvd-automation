# External imports
from typing import Any, TypedDict, Literal, List, Union

# Internal imports
from shared_types import AnnulusCondition, ConfigurationNumber, LineManufacturer
from utils.orcaflex import OrcaflexModel, OrcaflexObject


Buoy = TypedDict(
    'Buoy',
    {
        'type': Literal['single_grab', 'double_grab'],
        'link_objects': List[OrcaflexObject],
        'buoy_3D_object': OrcaflexObject,
        'min_distance_to_vcm_flange': float,  # m
        'submerged_mass': float,  # te
    },
)


Deadweight = TypedDict(
    'Deadweight',
    {
        'clump_type_object': OrcaflexObject,
        'distance_to_vcm_flange': float,  # m
        'mass': float,  # te
    },
)


BendingRestrictor = TypedDict(
    'BendingRestrictor',
    {
        'line_type_name': str,  # 'PO_Line&BR', 'AN_Line&BR', 'UEH_Line&BR'
        'start_section': int,
        'end_section': int,
        'cumulative_length': float,
        'length': float,
    },
)


AnalysisType = Literal['CVD1a', 'CVD2a']
Case = Literal['static', 'dynamic_heave_up']
LineType = Literal['AN', 'PO', 'UEH']

LineSection = Literal['Line', 'BendingRestrictor', 'Connector', 'Adapter']

LineTypeObjectData = TypedDict(
    'LineTypeObjectData',
    {
        'line_type_object': OrcaflexObject,
        'section': LineSection,
    },
)

BendingStiffnessData = TypedDict(
    'BendingStiffnessData',
    {
        'bending_stiffness_obj': OrcaflexObject,
        'section': LineSection,
    },
)

SeabedProfileType = Union[
    Literal[
        '0, 4, 8, 12m from flange',
        '0, 5, 10m from flange',
    ],
    None,  # If dredging
]

# VERY IMPORTANT!
# ALL_TAGS must REALLY contain all tags. If a tag is missing, the validation will not be created.

ALL_TAGS: List[str] = [
    # VCM
    'Maximum VCM Rotation Angle (deg)',
    'Maximum VCM Flange Tension Force (kN)',
    'Maximum VCM Flange Shear Force (kN)',
    'Maximum VCM Flange Bending Moment (kN.m)',
    # Line
    'Line Minimum Bending Radius (m)',
    'Minimum Line Vertical Seabed Clearance (m)',
    'Line Manufacturer',
    # Seabed
    'VCM A0 (m)',
    'VCM A45 (m)',
    'VCM A810 (m)',
    'VCM A12 (m)',
    # Bending Restrictor
    'Maximum Bending Restrictor Bending Moment (kN.m)',
    'Maximum Bending Restrictor Bending Moment Percentage (%)',
    'Maximum Bending Restrictor Shear Force (kN)',
    'Bending Restrictor Dry Annulus Bending Moment at Locking Bending Radius (kN.m)',
    'Bending Restrictor Flooded Annulus Bending Moment at Locking Bending Radius (kN.m)',
    # Buoys
    'Minimum Distance Between Buoy Grabs (m)',
    'Maximum Number of Buoys Per Grab',
    'Maximum Buoys Submerged Mass Per Grab (Te)',
    'Minimum Distance Between Buoys and VCM Flange (m)',
    'Minimum Distance Between Buoys and BR End (m)',
    # Deadweights
    'Minimum Distance Between Deadweights and VCM Flange (m)',
    'Minimum Distance Between Deadweights Grabs (m)',
    'Minimum Distance Between Deadweights and BR End (m)',
    'Maximum Deadweight Mass Per Grab (Te)',
    # Hummpback
    'Expected Distance Between Humpback Slings (m)',
    'Minimum Distance Between Humpback and BR End (m)',
]

ParsedModelGeneralTags = TypedDict(
    'ParsedModelGeneralTags',
    {
        # LLO: HEADS UP!!!
        # IF ADDING OR EDITING VALUES HERE, YOU NEED TO MAKE SURE TO UPDATE THE SAME
        # TypedDict USED WHEN THE MODEL IS BEING GENERATED
        # TODO: find a way to be able to use stickylib and share types between the script to
        # create the model and Post Calculation Actions
        # VCM
        'Maximum VCM Rotation Angle (deg)': float,
        'Maximum VCM Flange Tension Force (kN)': Union[float, None],
        'Maximum VCM Flange Shear Force (kN)': Union[float, None],
        'Maximum VCM Flange Bending Moment (kN.m)': Union[float, None],
        # Line
        'Line Minimum Bending Radius (m)': float,
        'Minimum Line Vertical Seabed Clearance (m)': float,
        'Line Manufacturer': LineManufacturer,
        # Seabed
        'VCM A0 (m)': float,
        'VCM A45 (m)': float,
        'VCM A810 (m)': float,
        'VCM A12 (m)': Union[float, None],
        # Bending Restrictor
        'Maximum Bending Restrictor Bending Moment (kN.m)': float,
        'Maximum Bending Restrictor Bending Moment Percentage (%)': float,
        'Maximum Bending Restrictor Shear Force (kN)': Union[float, None],
        'Bending Restrictor Dry Annulus Bending Moment at Locking Bending Radius (kN.m)': float,
        'Bending Restrictor Flooded Annulus Bending Moment at Locking Bending Radius (kN.m)': float,
        # Buoys
        'Minimum Distance Between Buoy Grabs (m)': float,
        'Maximum Number of Buoys Per Grab': float,
        'Maximum Buoys Submerged Mass Per Grab (Te)': float,
        'Minimum Distance Between Buoys and VCM Flange (m)': float,
        'Minimum Distance Between Buoys and BR End (m)': float,
        # Deadweights
        'Maximum Deadweight Mass Per Grab (Te)': float,
        'Minimum Distance Between Deadweights Grabs (m)': float,
        'Minimum Distance Between Deadweights and VCM Flange (m)': float,
        'Minimum Distance Between Deadweights and BR End (m)': float,
        # Humpback
        'Expected Distance Between Humpback Slings (m)': float,
        'Minimum Distance Between Humpback and BR End (m)': float,
    },
)


ModelData = TypedDict(
    'ModelData',
    {
        'OrcFxAPI': Any,
        'model': OrcaflexModel,
        'analysis_type': AnalysisType,
        'case': Case,
        'config_number': ConfigurationNumber,
        'line': OrcaflexObject,
        'line_type': LineType,
        'annulus_condition': AnnulusCondition,
        'line_types': List[LineTypeObjectData],
        'vcm_link': OrcaflexObject,
        'humpback_link': OrcaflexObject,
        'humbpack_sling_A': OrcaflexObject,
        'humpback_sling_B': OrcaflexObject,
        'vcm': OrcaflexObject,
        'bending_restrictor': BendingRestrictor,
        'used_deadweights': List[Deadweight],
        'avaliable_deadweights': List[Deadweight],
        'used_buoys': List[Buoy],
        'avaliable_buoys': List[Buoy],
        'bending_stiffness': List[BendingStiffnessData],
        'is_dredging': bool,
        'seabed_profile_type': SeabedProfileType,
        'parsed_model_general_tags': ParsedModelGeneralTags,
    },
)
