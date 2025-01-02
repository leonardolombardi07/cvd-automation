# External imports
from typing import TypedDict, Union, Literal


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

ParsedModelGeneralTags = TypedDict(
    'ParsedModelGeneralTags',
    {
        # LLO: HEADS UP!!!
        # MAKE SURE THIS IS IN SYNC WITH THE SAME TypedDict USED ON POST CALCULATION ACTIONS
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
