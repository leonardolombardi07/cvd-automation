# Internal imports
from shared_types import ValidationCriteria
from model.data import ModelData


def get_validation_criteria(model_data: ModelData) -> ValidationCriteria:
    general_tags = model_data['parsed_model_general_tags']
    return {
        # VCM
        'max_vcm_rotation_2_angle': general_tags[
            'Maximum VCM Rotation Angle (deg)'
        ],
        'max_vcm_flange_tension_force': general_tags[
            'Maximum VCM Flange Tension Force (kN)'
        ],
        'max_vcm_flange_shear_force': general_tags[
            'Maximum VCM Flange Shear Force (kN)'
        ],
        'max_vcm_flange_bending_moment': general_tags[
            'Maximum VCM Flange Bending Moment (kN.m)'
        ],
        # Line
        'line_minimum_bending_radius': general_tags[
            'Line Minimum Bending Radius (m)'
        ],
        'min_line_vertical_seabed_clearance': general_tags[
            'Minimum Line Vertical Seabed Clearance (m)'
        ],
        'line_manufacturer': general_tags['Line Manufacturer'],
        # Seabed
        'vcm_A0': general_tags['VCM A0 (m)'],
        'vcm_A45': general_tags['VCM A45 (m)'],
        'vcm_A810': general_tags['VCM A810 (m)'],
        'vcm_A12': general_tags['VCM A12 (m)'],
        # Bending Restrictor
        'max_bending_restrictor_bending_moment': general_tags[
            'Maximum Bending Restrictor Bending Moment (kN.m)'
        ],
        'max_bending_restrictor_bending_moment_percentage': general_tags[
            'Maximum Bending Restrictor Bending Moment Percentage (%)'
        ],
        'max_bending_restrictor_shear_force': general_tags[
            'Maximum Bending Restrictor Shear Force (kN)'
        ],
        'bending_restrictor_dry_annulus_bending_moment_at_locking_bending_radius': general_tags[
            'Bending Restrictor Dry Annulus Bending Moment at Locking Bending Radius (kN.m)'
        ],
        'bending_restrictor_flooded_annulus_bending_moment_at_locking_bending_radius': general_tags[
            'Bending Restrictor Flooded Annulus Bending Moment at Locking Bending Radius (kN.m)'
        ],
        # Buoys
        'min_distance_between_buoy_grabs': general_tags[
            'Minimum Distance Between Buoy Grabs (m)'
        ],
        'max_number_of_buoys_per_grab': general_tags[
            'Maximum Number of Buoys Per Grab'
        ],
        'max_buoys_submerged_mass_per_grab': general_tags[
            'Maximum Buoys Submerged Mass Per Grab (Te)'
        ],
        'min_distance_between_buoys_and_vcm_flange': general_tags[
            'Minimum Distance Between Buoys and VCM Flange (m)'
        ],
        'min_distance_between_buoys_and_br_end': general_tags[
            'Minimum Distance Between Buoys and BR End (m)'
        ],
        # Deadweights
        'max_deadweights_mass_per_grab': general_tags[
            'Maximum Deadweight Mass Per Grab (Te)'
        ],
        'min_distance_between_deadweight_grabs': general_tags[
            'Minimum Distance Between Deadweights Grabs (m)'
        ],
        'min_distance_between_deadweights_and_vcm_flange': general_tags[
            'Minimum Distance Between Deadweights and VCM Flange (m)'
        ],
        'min_distance_between_deadweights_and_br_end': general_tags[
            'Minimum Distance Between Deadweights and BR End (m)'
        ],
        # Humpback
        'expected_distance_between_humpback_slings': general_tags[
            'Expected Distance Between Humpback Slings (m)'
        ],
        'min_distance_between_humpback_and_br_end': general_tags[
            'Minimum Distance Between Humpback and BR End (m)'
        ],
    }
