# External imports
from typing import Any

# Internal imports
from utils.orcaflex import OrcaflexModel
from .shared_types import ParsedModelGeneralTags, ALL_TAGS


def get_parsed_model_general_tags(
    model: OrcaflexModel,
) -> ParsedModelGeneralTags:
    general = model.general

    def _get_parsed_tag_value(name: str) -> Any:
        try:
            val = str(general.tags[name])
            if val == 'None':
                return None

            try:
                return float(val)
            except:
                pass

            return val
        except:
            all_tags_as_str = ''.join([f'- {tag}\n' for tag in ALL_TAGS])

            raise ValueError(f"""Your model doesn't have tag "{name}". 
Please go to Model Browser -> General Tags and make sure your model has the following tags:
                             
{all_tags_as_str}""")

    return {
        # As cumbersome as it is, I prefer to repeat all values here and make sure the static checker
        # will catch any missing value.
        # VCM
        'Maximum VCM Rotation Angle (deg)': _get_parsed_tag_value(
            'Maximum VCM Rotation Angle (deg)'
        ),
        'Maximum VCM Flange Tension Force (kN)': _get_parsed_tag_value(
            'Maximum VCM Flange Tension Force (kN)'
        ),
        'Maximum VCM Flange Shear Force (kN)': _get_parsed_tag_value(
            'Maximum VCM Flange Shear Force (kN)'
        ),
        'Maximum VCM Flange Bending Moment (kN.m)': _get_parsed_tag_value(
            'Maximum VCM Flange Bending Moment (kN.m)'
        ),
        # Line
        'Line Minimum Bending Radius (m)': _get_parsed_tag_value(
            'Line Minimum Bending Radius (m)'
        ),
        'Minimum Line Vertical Seabed Clearance (m)': _get_parsed_tag_value(
            'Minimum Line Vertical Seabed Clearance (m)'
        ),
        'Line Manufacturer': _get_parsed_tag_value('Line Manufacturer'),
        # Seabed
        'VCM A0 (m)': _get_parsed_tag_value('VCM A0 (m)'),
        'VCM A45 (m)': _get_parsed_tag_value('VCM A45 (m)'),
        'VCM A810 (m)': _get_parsed_tag_value('VCM A810 (m)'),
        'VCM A12 (m)': _get_parsed_tag_value('VCM A12 (m)'),
        # Bending Restrictor
        'Maximum Bending Restrictor Bending Moment (kN.m)': _get_parsed_tag_value(
            'Maximum Bending Restrictor Bending Moment (kN.m)'
        ),
        'Maximum Bending Restrictor Bending Moment Percentage (%)': _get_parsed_tag_value(
            'Maximum Bending Restrictor Bending Moment Percentage (%)'
        ),
        'Maximum Bending Restrictor Shear Force (kN)': _get_parsed_tag_value(
            'Maximum Bending Restrictor Shear Force (kN)'
        ),
        'Bending Restrictor Dry Annulus Bending Moment at Locking Bending Radius (kN.m)': _get_parsed_tag_value(
            'Bending Restrictor Dry Annulus Bending Moment at Locking Bending Radius (kN.m)'
        ),
        'Bending Restrictor Flooded Annulus Bending Moment at Locking Bending Radius (kN.m)': _get_parsed_tag_value(
            'Bending Restrictor Flooded Annulus Bending Moment at Locking Bending Radius (kN.m)'
        ),
        # Buoys
        'Minimum Distance Between Buoy Grabs (m)': _get_parsed_tag_value(
            'Minimum Distance Between Buoy Grabs (m)'
        ),
        'Maximum Number of Buoys Per Grab': _get_parsed_tag_value(
            'Maximum Number of Buoys Per Grab'
        ),
        'Maximum Buoys Submerged Mass Per Grab (Te)': _get_parsed_tag_value(
            'Maximum Buoys Submerged Mass Per Grab (Te)'
        ),
        'Minimum Distance Between Buoys and VCM Flange (m)': _get_parsed_tag_value(
            'Minimum Distance Between Buoys and VCM Flange (m)'
        ),
        'Minimum Distance Between Buoys and BR End (m)': _get_parsed_tag_value(
            'Minimum Distance Between Buoys and BR End (m)'
        ),
        # Deadweights
        'Maximum Deadweight Mass Per Grab (Te)': _get_parsed_tag_value(
            'Maximum Deadweight Mass Per Grab (Te)'
        ),
        'Minimum Distance Between Deadweights Grabs (m)': _get_parsed_tag_value(
            'Minimum Distance Between Deadweights Grabs (m)'
        ),
        'Minimum Distance Between Deadweights and VCM Flange (m)': _get_parsed_tag_value(
            'Minimum Distance Between Deadweights and VCM Flange (m)'
        ),
        'Minimum Distance Between Deadweights and BR End (m)': _get_parsed_tag_value(
            'Minimum Distance Between Deadweights and BR End (m)'
        ),
        # Humpback
        'Expected Distance Between Humpback Slings (m)': _get_parsed_tag_value(
            'Expected Distance Between Humpback Slings (m)'
        ),
        'Minimum Distance Between Humpback and BR End (m)': _get_parsed_tag_value(
            'Minimum Distance Between Humpback and BR End (m)'
        ),
    }
