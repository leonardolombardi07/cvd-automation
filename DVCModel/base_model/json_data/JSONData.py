# External Imports
from typing import TypedDict, Literal, List, Union, Tuple

# Internal Imports
from ...shared_types import AnalysisType

BSDataLineType = Literal[
    'Annulus Line (AN)', 'Umbilical (UEH)', 'Production Line (PO)'
]


UEHBSData = TypedDict(
    'UEHBSData',
    {
        'Line Type': BSDataLineType,
        'Curvature [rad/m]': List[float],
        'Bending Moment [kN.m]': List[float],
        'CVD_Type': AnalysisType,
        'CVD_Name': str,
        'CVD_Path': str,
        'Technical_Report': Union[str, None],
    },
)


ANBSData = TypedDict(
    'ANBSData',
    {
        'Line Type': BSDataLineType,
        'AN_BS_Dry_Bore_Curvature [rad/m]': List[float],
        'AN_BS_Dry_Bore_Bend Moment [kN.m]': List[float],
        'AN_BS_Dry_Bore&BR_Curvature [rad/m]': List[float],
        'AN_BS_Dry_Bore&BR_Bend Moment [kN.m]': List[float],
        'AN_BS_Flo_Bore_Curvature [rad/m]': List[float],
        'AN_BS_Flo_Bore_Bend Moment [kN.m]': List[float],
        'AN_BS_Flo_Bore&BR_Curvature [rad/m]': List[float],
        'AN_BS_Flo_Bore&BR_Bend Moment [kN.m]': List[float],
        'CVD_Type': Literal['CVD1a', 'CVD2a'],
        'CVD_Name': str,
        'CVD_Path': str,
        'Technical_Report': Union[str, None],
    },
)

POBSData = TypedDict(
    'POBSData',
    {
        'Line Type': BSDataLineType,
        'PO_BS_Dry_Bore_Curvature [rad/m]': List[float],
        'PO_BS_Dry_Bore_Bend Moment [kN.m]': List[float],
        'PO_BS_Dry_Bore&BR_Curvature [rad/m]': List[float],
        'PO_BS_Dry_Bore&BR_Bend Moment [kN.m]': List[float],
        'PO_BS_Flo_Bore_Curvature [rad/m]': List[float],
        'PO_BS_Flo_Bore_Bend Moment [kN.m]': List[float],
        'PO_BS_Flo_Bore&BR_Curvature [rad/m]': List[float],
        'PO_BS_Flo_Bore&BR_Bend Moment [kN.m]': List[float],
        'CVD_Type': Literal['CVD1a', 'CVD2a'],
        'CVD_Name': str,
        'CVD_Path': str,
        'Technical_Report': Union[str, None],
    },
)


BSData = Union[UEHBSData, ANBSData, POBSData]

LineTypeData = TypedDict(
    'LineTypeData',
    {
        'Stream': str,
        'Name_Line_Type': str,
        'Outer Diameter [m]': float,
        'Inner Diameter [m]': float,
        'MassPerUnitLength': float,
        'Minimum Bend Radii X [m]': float,
        'Minimum Bend Radii Y [m]': Union[Literal['~'], float],
        'Bending Stiffness X [kN.m2]': Union[str, float],
        'Bending Stiffness Y [kN.m2]': Union[Literal['~'], float],
        'Axial Stiffness [kN]': float,
        'Drag Lift Normal Diameter [m]': float,
        'Drag Lift Axial Diameter [m]': Union[Literal['~'], float],
        'Contact Diameter [m]': float,
    },
)

VCMData = TypedDict(
    'VCMData',
    {
        'Stream': str,
        'Name_VCM_tag': str,
        'Initial Position X': float,
        'Initial Position Y': float,
        'Initial Position Z': float,
        'Initial Attitude X': float,
        'Initial Attitude Y': float,
        'Initial Attitude Z': float,
        'Mass': float,
        'Moments of Inertia X': float,
        'Moments of Inertia Y': float,
        'Moments of Inertia Z': float,
        'Centre of Mass X': float,
        'Centre of Mass Y': float,
        'Centre of Mass Z': float,
        'Volume': float,
        'Bulk Modulus': str,
        'Height': float,
        'Centre Of Volume X': float,
        'Centre Of Volume Y': float,
        'Centre Of Volume Z': float,
        'Vertex_X': List[float],
        'Vertex_Y': List[float],
        'Vertex_Z': List[float],
        'EdgeFrom': List[int],
        'EdgeTo': List[int],
        'EdgeDiameter': List[float],
        'Connection_SHAPES': str,
        'Origin_SHAPES_X': float,
        'Origin_SHAPES_Y': float,
        'Origin_SHAPES_Z': float,
        'Connection_LIFT': str,
        'Origin_LIFT_X': float,
        'Origin_LIFT_Y': float,
        'Origin_LIFT_Z': float,
    },
)


LineData = TypedDict(
    'LineData',
    {
        'Stream': str,
        'Name_line': str,
        'Connection_A': str,
        'Connection_A_X': float,
        'Connection_A_Y': float,
        'Connection_A_Z': float,
        'Connection_A_Azm': float,
        'Connection_A_Dec': float,
        'Connection_A_Gamma': float,
        'ReleaseStage_A': Union[Literal['~'], str],
        'Connection_B': str,
        'Connection_B_X': float,
        'Connection_B_Y': float,
        'Connection_B_Z': float,
        'Connection_B_Azm': float,
        'Connection_B_Dec': float,
        'Connection_B_Gamma': float,
        'ReleaseStage_B': Union[Literal['~'], str],
    },
)

LineSectionData = TypedDict(
    'LineSectionData',
    {'Line_Type': str, 'Length': float, 'TargetSegmentLength': float},
)

LineContentsData = TypedDict('LineContentsData', {'Contents_Density': float})


BuoyTypeData = TypedDict(
    'BuoyTypeData',
    {
        'Stream': str,
        'Name_buoy': str,
        'InitialPositionX': float,
        'InitialPositionY': float,
        'InitialPositionZ': float,
        'Mass': float,
        'Volume': float,
        'BulkModulus': str,
        'Height': float,
        'Drag_Area_X': float,
        'Drag_Area_Y': float,
        'Drag_Area_Z': float,
        'Cd_X': float,
        'Cd_Y': float,
        'Cd_Z': float,
        'Ca_X': float,
        'Ca_Y': float,
        'Ca_Z': float,
    },
)

LinkTypeData = TypedDict(
    'LinkTypeData',
    {
        'Stream': str,
        'Name_link': str,
        'Connection_Name_EndA': str,
        'Connection_X_EndA': float,
        'Connection_Y_EndA': float,
        'Connection_Z_EndA': float,
        'Connection_Name_EndB': str,
        'Connection_X_EndB': float,
        'Connection_Y_EndB': float,
        'Connection_Z_EndB': float,
        'UnstretchedLength': float,
        'Stiffness': float,
    },
)


WinchTypeData = TypedDict(
    'WinchTypeData',
    {
        'Stream': str,
        'Name_winch': str,
        'WinchType_Connection1': str,
        'Connection_X_Fixed': float,
        'Connection_Y_Fixed': float,
        'Connection_Z_Fixed': float,
        'WinchType_Connection2': str,
        'Connection_X': float,
        'Connection_Y': float,
        'Connection_Z': float,
        'Stiffness': float,
        'Damping': float,
        'StageMode_Specified_Length1': float,
        'StageMode_Specified_Payout2': float,
        'StageMode_Specified_Payout3': float,
        'StageMode_Specified_Payout4': float,
    },
)

EnvironmentData = TypedDict(
    'EnvironmentData',
    {
        'Stream': str,
        'Dist. Origin - 5m before flange [m]': float,
        'Dist. Origin - flange [m]': float,
        'Dist. Origin - 5m (or 4m) after flange [m]': float,
        'Dist. Origin - 10m (or 8m) after flange [m]': float,
        'Dist. Origin - 50m (or 12m) after flange [m]': float,
        'Dist. Origin - 60m after flange [m]': float,
        'Z - 5m before flange [m]': float,
        'Z - flange [m]': float,
        'Z - 5m (or 4m) after flange [m]': float,
        'Z - 10m (or 8m) after flange [m]': float,
        'Z - 50m (or 12m) after flange [m]': float,
        'Z - 60m after flange [m]': float,
    },
)

SimulationData = TypedDict(
    'SimulationData',
    {
        'CVD_Type': Literal['CVD1a', 'CVD2a'],
        'CVD_Name': str,
        'CVD_Orcaflex_Filename': str,
        'CVD_Path': str,
    },
)

CVD1Data = Tuple[
    LineTypeData,
    LineTypeData,
    LineTypeData,
    VCMData,
    LineData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineContentsData,
    BuoyTypeData,
    BuoyTypeData,
    BuoyTypeData,
    LinkTypeData,
    LinkTypeData,
    LinkTypeData,
    LinkTypeData,
    WinchTypeData,
    EnvironmentData,
    SimulationData,
]

CVD2Data = Tuple[
    LineTypeData,
    LineTypeData,
    LineTypeData,
    VCMData,
    LineData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineSectionData,
    LineContentsData,
    BuoyTypeData,
    BuoyTypeData,
    BuoyTypeData,
    BuoyTypeData,
    BuoyTypeData,
    LinkTypeData,
    LinkTypeData,
    LinkTypeData,
    LinkTypeData,
    LinkTypeData,
    LinkTypeData,
    LinkTypeData,
    WinchTypeData,
    EnvironmentData,
    SimulationData,
]


Data = Union[CVD1Data, CVD2Data]

JSONData = TypedDict(
    'JSONData',
    {
        'data': Data,
        'bs_data': BSData,
    },
)
