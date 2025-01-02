# External imports
import OrcFxAPI  # type: ignore
import math
from typing import List, Dict, TypedDict, cast
import json
import logging

# Internal imports
from ...shared_types import Inputs, VesselName, LineType
from .bs_data import get_bs_data_from_inputs
from ..json_data import (
    create_base_model_from_json_data,
    JSONData,
    Data,
    LineTypeData,
    VCMData,
    LineData,
    LineSectionData,
    LineContentsData,
    BuoyTypeData,
    LinkTypeData,
    WinchTypeData,
    EnvironmentData,
    SimulationData,
    CVD1Data,
    CVD2Data,
)
from ...utils import set_inputs_tag


logger = logging.getLogger(name=__name__)


def create_base_model(inputs: Inputs) -> OrcFxAPI.Model:
    logger.info('Creating base model...')

    logger.info('Inputs')
    logger.info(json.dumps(inputs, indent=4))
    json_data = get_json_data_from_inputs(inputs=inputs)

    model = create_base_model_from_json_data(json_data=json_data)

    set_inputs_tag(model=model, inputs=inputs)

    return model


def get_json_data_from_inputs(inputs: Inputs) -> JSONData:
    return {
        'data': _get_data_from_inputs(inputs=inputs),
        'bs_data': get_bs_data_from_inputs(inputs=inputs),
    }


# ----- CONSTANTS -----
SEA_WATER_DENSITY = 1025  # kg/m^3
LINE_WINCH_LENGTH = 50  # m
# ----- END OF CONSTANTS -----

# ----- ORCAFLEX OBJECT NAMES -----
VCM_NAME = 'VCM'
VCM_LINK_NAME = 'VCMLink'
HUMPBACK_WINCH_BUOY_NAME = 'HumpbackWinchBuoy'
HUMPBACK_SLING_BUOY_NAME = 'HumpbackSlingBuoy'
HUMPBACK_SLING_A_NAME = 'HumpbackSlingA'
HUMPBACK_SLING_B_NAME = 'HumpbackSlingB'
HUMPBACK_LINK_NAME = 'HumpbackLink'


def _get_line_name(inputs: Inputs) -> LineType:
    return inputs['line']['type']


def _get_line_line_type_name(line_name: LineType) -> str:
    return f'{line_name}_Line'


def _get_bending_restrictor_line_type_name(line_name: LineType) -> str:
    return f'{line_name}_Line&BR'


def _get_end_fitting_line_type_name(line_name: LineType) -> str:
    return f'{line_name}_Connector'


def _get_line_winch_name(line_name: LineType) -> str:
    return f'{line_name}_Winch'


def _get_buoy_name(buoyancy: float) -> str:
    buoyancy_as_str = str(int(buoyancy * 1000))
    if buoyancy * 1000 < 1000:
        buoyancy_as_str = f'0{buoyancy_as_str}'
    return f'{buoyancy_as_str}kgf_Buoy'


def _get_buoy_link_name(buoyancy: float) -> str:
    buoy_name = _get_buoy_name(buoyancy)
    return f'{buoy_name}Link'


UEH_BENDING_STIFFNESS_NAME = 'UEH_Datasheet&BR'


def _get_line_bending_stiffness_dry_name(line_name: LineType) -> str:
    return f'{line_name}_BS_DryAnnulus'


def _get_line_bending_stiffness_flo_name(line_name: LineType) -> str:
    return f'{line_name}_BS_FloAnnulus'


def _get_line_br_bending_stiffness_dry_name(line_name: LineType) -> str:
    return f'{line_name}_BS_DryAnnulus&BR'


def _get_line_br_bending_stiffness_flo_name(line_name: LineType) -> str:
    return f'{line_name}_BS_FloAnnulus&BR'


# ----- END OF ORCAFLEX OBJECT NAMES -----


class MissingBendingRestrictorError(Exception):
    pass


class InvalidAnalysisTypeError(Exception):
    pass


class InvalidSeabedProfileError(Exception):
    pass


def _get_data_from_inputs(inputs: Inputs) -> Data:
    line_sections_data = _get_line_sections_data(inputs=inputs)
    buoys_data = _get_buoys_data(inputs=inputs)

    line_contents_data: LineContentsData = {
        'Contents_Density': inputs['line']['content_density'] or 0,
    }

    simulation_data: SimulationData = {
        'CVD_Type': inputs['analysis']['analysis_type'],
        'CVD_Name': inputs['project']['analysis_id'],
        # We don't have a folder, so we just use the analysis_id
        'CVD_Orcaflex_Filename': inputs['project']['analysis_id'],
        'CVD_Path': f'{inputs["project"]["analysis_id"]}_C1_pos1',
    }

    if inputs['analysis']['analysis_type'] == 'CVD1a':
        return cast(
            CVD1Data,
            (
                # Line Types
                _get_flexible_line_line_type(inputs=inputs),
                _get_bending_restrictor_line_type(inputs=inputs),
                _get_end_fitting_line_type(inputs=inputs),
                # VCM
                _get_vcm_data(inputs=inputs),
                # Line
                _get_line_data(
                    inputs=inputs,
                    line_sections=line_sections_data,
                ),
                *line_sections_data,
                line_contents_data,
                # Buoys
                *buoys_data['buoys_data'],
                # Links
                *buoys_data['buoy_links_data'],
                _get_vcm_link_data(inputs=inputs),
                _get_winch_data(inputs=inputs),
                _get_environment_data(inputs=inputs),
                simulation_data,
            ),
        )

    elif inputs['analysis']['analysis_type'] == 'CVD2a':
        return cast(
            CVD2Data,
            (
                # Line Types
                _get_flexible_line_line_type(inputs=inputs),
                _get_bending_restrictor_line_type(inputs=inputs),
                _get_end_fitting_line_type(inputs=inputs),
                # VCM
                _get_vcm_data(inputs=inputs),
                # Line
                _get_line_data(
                    inputs=inputs,
                    line_sections=line_sections_data,
                ),
                *line_sections_data,
                line_contents_data,
                # Buoys
                *buoys_data['buoys_data'],
                _get_humpback_sling_buoy_data(inputs=inputs),
                _get_humpback_winch_buoy_data(inputs=inputs),
                # Links
                *buoys_data['buoy_links_data'],
                _get_humpback_sling_A_data(inputs=inputs),
                _get_humpback_sling_B_data(inputs=inputs),
                _get_humpback_link_data(inputs=inputs),
                _get_vcm_link_data(inputs=inputs),
                _get_winch_data(inputs=inputs),
                _get_environment_data(inputs=inputs),
                simulation_data,
            ),
        )

    else:
        raise InvalidAnalysisTypeError


def _get_flexible_line_line_type(inputs: Inputs) -> LineTypeData:
    line = inputs['line']
    LineWAirEmpty = line['weight_in_air_empty']
    LineWAirFull = line['weight_in_air_full']
    LineWWatEmpty = line['weight_in_water_empty']
    LineWWatFull = line['weight_in_water_full']

    def _get_outer_diameter():
        if line['type'] == 'UEH':
            return math.sqrt(
                ((LineWAirEmpty - LineWWatEmpty) * 4)
                / (SEA_WATER_DENSITY * math.pi)
            )

        return math.sqrt(
            ((LineWWatFull - LineWAirFull) * 4)  # type: ignore
            / (SEA_WATER_DENSITY * math.pi)
        )

    def _get_inner_diameter():
        if line['type'] == 'UEH':
            return 0

        return math.sqrt(
            ((LineWAirFull - LineWAirEmpty) * 4)  # type: ignore
            / (SEA_WATER_DENSITY * math.pi)
        )

    def _get_bending_stiffness():
        if line['type'] == 'UEH':
            return line['bending_stiffness']

        if line['manufacturer'] == 'Wellstream':
            return _get_line_bending_stiffness_flo_name(line['type'])

        return _get_line_bending_stiffness_dry_name(line['type'])

    return {
        'Stream': '=============================== LINE TYPE STREAM ================================',
        'Name_Line_Type': _get_line_line_type_name(line['type']),
        'Outer Diameter [m]': _get_outer_diameter(),
        'Inner Diameter [m]': _get_inner_diameter(),
        'MassPerUnitLength': LineWAirEmpty / 1000,
        'Minimum Bend Radii X [m]': inputs['validation_criteria'][
            'line_minimum_bending_radius'
        ],
        'Minimum Bend Radii Y [m]': '~',
        'Bending Stiffness X [kN.m2]': _get_bending_stiffness(),
        'Bending Stiffness Y [kN.m2]': '~',
        'Axial Stiffness [kN]': line['axial_stiffness'],
        'Drag Lift Normal Diameter [m]': line['outside_diameter'],
        'Drag Lift Axial Diameter [m]': '~',
        'Contact Diameter [m]': line['outside_diameter'],
    }


def _get_bending_restrictor_line_type(inputs: Inputs) -> LineTypeData:
    bending_restrictor = inputs['bending_restrictor']
    if bending_restrictor is None:
        raise MissingBendingRestrictorError

    line = inputs['line']
    line_type = inputs['line']['type']
    LineWAirEmpty = inputs['line']['weight_in_air_empty']
    LineWWatEmpty = inputs['line']['weight_in_water_empty']

    BRWAir = bending_restrictor['weight_in_air']
    BRWWat = bending_restrictor['weight_in_water']
    length = bending_restrictor['total_free_length']

    def _get_outer_diameter():
        numerator = 4 * (
            (LineWAirEmpty + BRWAir / length)
            - (LineWWatEmpty + BRWWat / length)
        )
        return math.sqrt(numerator / (SEA_WATER_DENSITY * math.pi))

    def _get_bending_stiffness():
        if line['type'] == 'UEH':
            return UEH_BENDING_STIFFNESS_NAME

        if line['manufacturer'] == 'Wellstream':
            return _get_line_br_bending_stiffness_flo_name(line['type'])

        return _get_line_br_bending_stiffness_dry_name(line['type'])

    return {
        'Stream': '=============================== LINE TYPE STREAM ================================',
        'Name_Line_Type': _get_bending_restrictor_line_type_name(line_type),
        'Outer Diameter [m]': _get_outer_diameter(),
        'Inner Diameter [m]': _get_line_line_type_inner_diameter(inputs=inputs),
        'MassPerUnitLength': (LineWAirEmpty + (BRWAir / length)) / 1000,
        'Minimum Bend Radii X [m]': bending_restrictor[
            'locking_bending_radius'
        ],
        'Minimum Bend Radii Y [m]': '~',
        'Bending Stiffness X [kN.m2]': _get_bending_stiffness(),
        'Bending Stiffness Y [kN.m2]': '~',
        'Axial Stiffness [kN]': inputs['line']['axial_stiffness'],
        'Drag Lift Normal Diameter [m]': bending_restrictor['outside_diameter'],
        'Drag Lift Axial Diameter [m]': '~',
        'Contact Diameter [m]': bending_restrictor['outside_diameter'],
    }


def _get_end_fitting_line_type(inputs: Inputs) -> LineTypeData:
    end_fitting = inputs['end_fitting']
    line = inputs['line']
    adapter = inputs['adapter']
    bending_restrictor = inputs['bending_restrictor']
    if bending_restrictor is None:
        raise MissingBendingRestrictorError

    EndWAir = end_fitting['weight_in_air']
    EndWWat = end_fitting['weight_in_water']
    EndLength = end_fitting['length']

    def _get_outer_diameter():
        if adapter is None:
            numerator = 4 * ((EndWAir / EndLength) - (EndWWat / EndLength))
            return math.sqrt(numerator / (SEA_WATER_DENSITY * math.pi))

        AdapWAir = adapter['weight_in_air']
        AdapWWat = adapter['weight_in_water']
        AdapLength = adapter['length']

        numerator = 4 * (
            ((EndWAir + AdapWAir) / (EndLength + AdapLength))
            - ((EndWWat + AdapWWat) / (EndLength + AdapLength))
        )
        return math.sqrt(numerator / (SEA_WATER_DENSITY * math.pi))

    def _get_mass_per_unit_length():
        if adapter is None:
            return (EndWAir / EndLength) / 1000

        AdapterWAir = adapter['weight_in_air']
        AdapterLength = adapter['length']
        return ((EndWAir + AdapterWAir) / (EndLength + AdapterLength)) / 1000

    outer_diameter = _get_outer_diameter()
    inner_diameter = _get_line_line_type_inner_diameter(inputs=inputs)

    def _get_axial_stiffness():
        return (
            (math.pi * (outer_diameter**2 - inner_diameter**2) / 4)
            * 210
            * (10**6)
        )

    def _get_bending_stiffness():
        return (
            (math.pi * (outer_diameter**4 - inner_diameter**4) / 64)
            * 210
            * (10**6)
        )

    return {
        'Stream': '=============================== LINE TYPE STREAM ================================',
        'Name_Line_Type': _get_end_fitting_line_type_name(line['type']),
        'Outer Diameter [m]': outer_diameter,
        'Inner Diameter [m]': inner_diameter,
        'MassPerUnitLength': _get_mass_per_unit_length(),
        'Minimum Bend Radii X [m]': bending_restrictor[
            'locking_bending_radius'
        ],
        'Minimum Bend Radii Y [m]': '~',
        'Bending Stiffness X [kN.m2]': _get_bending_stiffness(),
        'Bending Stiffness Y [kN.m2]': '~',
        'Axial Stiffness [kN]': _get_axial_stiffness(),
        'Drag Lift Normal Diameter [m]': outer_diameter,
        'Drag Lift Axial Diameter [m]': '~',
        'Contact Diameter [m]': end_fitting['outside_diameter'],
    }


def _get_line_line_type_inner_diameter(inputs: Inputs):
    line = inputs['line']
    if line['type'] == 'UEH':
        return 0

    LineWWatFull = line['weight_in_water_full']
    LineWWatEmpty = line['weight_in_water_empty']
    return math.sqrt(
        ((LineWWatFull - LineWWatEmpty) * 4)  # type: ignore
        / (SEA_WATER_DENSITY * math.pi)
    )


def _get_vcm_data(inputs: Inputs) -> VCMData:
    VCM = inputs['VCM']

    water_depth = inputs['analysis']['water_depth']
    mass = VCM['weight_in_air'] / 1000

    CoMX = (VCM['E'] - VCM['C']) / 1000
    CoMY = (VCM['H'] or 0) / 1000
    CoMZ = (VCM['F'] - VCM['D']) / 1000

    vertex_x_second_point = max(
        4 * (VCM['G'] - VCM['C']) / 1000, abs((VCM['E'] - VCM['C']) / 1000)
    )

    Vertex_X: List[float] = [
        0,
        vertex_x_second_point,
        vertex_x_second_point,
        0,
        0,
        vertex_x_second_point,
        vertex_x_second_point,
        0,
        vertex_x_second_point / 2,
        vertex_x_second_point / 2,
        0,
        -VCM['C'] / 1000,
    ]

    Vertex_Y: List[float] = [
        (VCM['G'] - VCM['C']) / 1000,
        (VCM['G'] - VCM['C']) / 1000,
        (VCM['G'] - VCM['C']) / 1000,
        (VCM['G'] - VCM['C']) / 1000,
        -(VCM['G'] - VCM['C']) / 1000,
        -(VCM['G'] - VCM['C']) / 1000,
        -(VCM['G'] - VCM['C']) / 1000,
        -(VCM['G'] - VCM['C']) / 1000,
        0,
        0,
        0,
        0,
    ]

    Vertex_Z: List[float] = [
        0,
        0,
        0.8 * (VCM['F'] - VCM['D']) / 1000,
        0.8 * (VCM['F'] - VCM['D']) / 1000,
        0,
        0,
        0.8 * (VCM['F'] - VCM['D']) / 1000,
        0.8 * (VCM['F'] - VCM['D']) / 1000,
        0.8 * (VCM['F'] - VCM['D']) / 1000,
        (VCM['F'] + VCM['B']) / 1000,
        (VCM['F'] + VCM['B']) / 1000,
        VCM['F'] / 1000,
    ]

    return {
        'Stream': '=============================== VCM STREAM ================================',
        'Name_VCM_tag': VCM_NAME,
        'Initial Position X': 0,
        'Initial Position Y': 0,
        'Initial Position Z': -(water_depth - ((VCM['A0'] - VCM['F']) / 1000)),
        'Initial Attitude X': 0,
        'Initial Attitude Y': 0,
        'Initial Attitude Z': 0,
        'Mass': VCM['weight_in_air'] / 1000,
        'Moments of Inertia X': mass * (CoMY**2 + CoMZ**2),
        'Moments of Inertia Y': mass * (CoMX**2 + CoMZ**2),
        'Moments of Inertia Z': mass * (CoMX**2 + CoMY**2),
        'Centre of Mass X': CoMX,
        'Centre of Mass Y': CoMY,
        'Centre of Mass Z': CoMZ,
        'Volume': (VCM['weight_in_air'] - VCM['weight_in_water'])
        / SEA_WATER_DENSITY,
        'Bulk Modulus': 'Infinity',
        'Height': (VCM['F'] + VCM['B']) / 1000,
        'Centre Of Volume X': CoMX,
        'Centre Of Volume Y': CoMY,
        'Centre Of Volume Z': CoMZ,
        'Vertex_X': Vertex_X,
        'Vertex_Y': Vertex_Y,
        'Vertex_Z': Vertex_Z,
        'EdgeFrom': [
            1,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            1,
            2,
            3,
            4,
            9,
            10,
            11,
        ],
        'EdgeTo': [
            2,
            3,
            4,
            1,
            6,
            7,
            8,
            5,
            5,
            6,
            7,
            8,
            10,
            11,
            12,
        ],
        'EdgeDiameter': Vertex_Z,
        'Connection_SHAPES': VCM_NAME,
        'Origin_SHAPES_X': CoMX,
        'Origin_SHAPES_Y': CoMY - 0.005,
        'Origin_SHAPES_Z': CoMZ,
        'Connection_LIFT': VCM_NAME,
        'Origin_LIFT_X': Vertex_X[-2],
        'Origin_LIFT_Y': Vertex_Y[-2] - 0.005,
        'Origin_LIFT_Z': Vertex_Z[-3],
    }


def _get_line_data(
    inputs: Inputs, line_sections: List[LineSectionData]
) -> LineData:
    VCM = inputs['VCM']
    analysis = inputs['analysis']

    if analysis['analysis_type'] == 'CVD1a':
        return {
            'Stream': '=============================== LINE STREAM ================================',
            'Name_line': _get_line_name(inputs=inputs),
            'Connection_A': 'Free',
            'Connection_A_X': -analysis['DPM'],
            'Connection_A_Y': 0,
            'Connection_A_Z': -LINE_WINCH_LENGTH,
            'Connection_A_Azm': 180,
            'Connection_A_Dec': 180,
            'Connection_A_Gamma': 0,
            'ReleaseStage_A': '~',
            'Connection_B': VCM_NAME,
            'Connection_B_X': -VCM['C'] / 1000,
            'Connection_B_Y': 0,
            'Connection_B_Z': VCM['F'] / 1000,
            'Connection_B_Azm': 360,
            'Connection_B_Dec': VCM['alpha'],
            'Connection_B_Gamma': 0,
            'ReleaseStage_B': '~',
        }

    elif analysis['analysis_type'] == 'CVD2a':
        sum_of_sections_length = sum(
            line_section['Length'] for line_section in line_sections
        )
        return {
            'Stream': '=============================== LINE STREAM ================================',
            'Name_line': _get_line_name(inputs=inputs),
            'Connection_A': VCM_NAME,
            'Connection_A_X': -VCM['C'] / 1000,
            'Connection_A_Y': 0,
            'Connection_A_Z': VCM['F'] / 1000,
            'Connection_A_Azm': 180,
            'Connection_A_Dec': 180 - VCM['alpha'],
            'Connection_A_Gamma': 0,
            'ReleaseStage_A': '~',
            'Connection_B': 'Free',
            'Connection_B_X': -sum_of_sections_length * 0.95,
            'Connection_B_Y': 0,
            'Connection_B_Z': -analysis['water_depth'],
            'Connection_B_Azm': 180,
            'Connection_B_Dec': 90,
            'Connection_B_Gamma': 0,
            'ReleaseStage_B': '~',
        }

    else:
        raise InvalidAnalysisTypeError


def _get_line_sections_data(inputs: Inputs) -> List[LineSectionData]:
    analysis = inputs['analysis']
    line = inputs['line']
    bending_restrictor = inputs['bending_restrictor']
    end_fitting = inputs['end_fitting']
    adapter = inputs['adapter']

    if bending_restrictor is None:
        raise MissingBendingRestrictorError

    def _s(
        line_type: str, length: float, target_segment_length: float
    ) -> LineSectionData:
        return {
            'Line_Type': line_type,
            'Length': length,
            'TargetSegmentLength': target_segment_length,
        }

    bending_restrictor_section = _s(
        _get_bending_restrictor_line_type_name(line['type']),
        bending_restrictor['total_free_length'],
        0.2,
    )

    end_fitting_section_length = end_fitting['length']
    if adapter:
        end_fitting_section_length += adapter['length']
    connector_section = _s(
        _get_end_fitting_line_type_name(line['type']),
        end_fitting_section_length,
        end_fitting_section_length / 2,
    )

    line_line_type_name = _get_line_line_type_name(line['type'])

    if analysis['analysis_type'] == 'CVD1a':
        wd = analysis['water_depth']
        return [
            _s(line_line_type_name, 25, 2),
            _s(
                line_line_type_name,
                wd * math.cos(math.pi / 180) - 85 - LINE_WINCH_LENGTH,
                8,
            ),
            _s(line_line_type_name, 20, 2),
            _s(line_line_type_name, 20, 0.5),
            _s(line_line_type_name, 20, 0.2),
            bending_restrictor_section,
            connector_section,
        ]

    return [
        connector_section,
        bending_restrictor_section,
        _s(line_line_type_name, 50, 0.2),
        _s(line_line_type_name, 20, 0.5),
        _s(line_line_type_name, 20, 0.5),
        _s(line_line_type_name, 20, 0.5),
        _s(line_line_type_name, 20, 0.5),
    ]


def _get_winch_data(inputs: Inputs) -> WinchTypeData:
    line = inputs['line']
    analysis = inputs['analysis']

    def _get_payout3() -> float:
        if analysis['analysis_type'] == 'CVD2a':
            return -0.5

        vessel_to_limiting_Hs_conversion: Dict[
            VesselName, Dict[float, float]
        ] = {
            'PLSV 550t': {
                3: 2.43,
                2.5: 2.02,
                2.2: 1.8,
            },
            'Seven Seas': {
                3: 2.68,
                2.5: 2.23,
                2: 1.8,
            },
            'Seven Cruzeiro': {
                3: 2.43,
                2.5: 2.02,
                2.2: 1.8,
            },
            'Seven Rio': {
                3: 2.43,
                2.5: 2.02,
                2.2: 1.8,
            },
        }

        vessel = analysis['vessel_buoys']
        limiting_Hs = cast(float, analysis['limiting_Hs'])
        value = vessel_to_limiting_Hs_conversion[vessel].get(limiting_Hs, None)
        if value is not None:
            return -value  # It must be negative!!

        raise ValueError(
            f'Invalid vessel "{vessel}" or limiting_hs "{limiting_Hs}"'
        )

    winch_connection2 = (
        HUMPBACK_WINCH_BUOY_NAME
        if analysis['analysis_type'] == 'CVD2a'
        else _get_line_name(inputs=inputs)
    )

    return {
        'Stream': '=============================== WINCH STREAM ================================',
        'Name_winch': _get_line_winch_name(line['type']),
        'WinchType_Connection1': 'Fixed',
        'Connection_X_Fixed': -analysis['DPM'],
        'Connection_Y_Fixed': 0,
        'Connection_Z_Fixed': 0,
        'WinchType_Connection2': winch_connection2,
        'Connection_X': 0,
        'Connection_Y': 0,
        'Connection_Z': 0,
        'Stiffness': 10000000,
        'Damping': 0.01,
        'StageMode_Specified_Length1': LINE_WINCH_LENGTH,
        'StageMode_Specified_Payout2': 0,
        'StageMode_Specified_Payout3': _get_payout3(),
        'StageMode_Specified_Payout4': 0,
    }


BuoysData = TypedDict(
    'BuoysData',
    {
        'buoys_data': List[BuoyTypeData],
        'buoy_links_data': List[LinkTypeData],
    },
)


def _get_buoys_data(inputs: Inputs) -> BuoysData:
    avaliable_buoys = inputs['available_buoys']
    submerged_masses = [buoy['submerged_mass'] for buoy in avaliable_buoys]

    buoys_data: List[BuoyTypeData] = []
    buoy_links_data: List[LinkTypeData] = []

    for i, submerged_mass in enumerate(submerged_masses):
        submerged_mass /= 1000
        buoy_name = _get_buoy_name(submerged_mass)
        initial_x = 210 - (i + 1) * 10
        mass = submerged_mass / 0.7
        volume = mass * 1.7 / (SEA_WATER_DENSITY / 1000)
        height = (9 * volume / math.pi) ** (1 / 3)
        drag_area_x = height**2 / 1.5
        buoys_data.append(
            {
                'Stream': '=============================== BUOY STREAM ================================',
                'Name_buoy': buoy_name,
                'InitialPositionX': initial_x,
                'InitialPositionY': 0,
                'InitialPositionZ': -15,
                'Mass': mass,
                'Volume': volume,
                'BulkModulus': 'Infinity',
                'Height': height,
                'Drag_Area_X': drag_area_x,
                'Drag_Area_Y': drag_area_x,
                'Drag_Area_Z': math.pi * (height / 1.5 / 2) ** 2,
                'Cd_X': 1,
                'Cd_Y': 1,
                'Cd_Z': 0.88,
                'Ca_X': 0.657,
                'Ca_Y': 0.657,
                'Ca_Z': 0.637,
            }
        )

        buoy_links_data.append(
            {
                'Stream': '=============================== LINKS STREAM ================================',
                'Name_link': _get_buoy_link_name(submerged_mass),
                'Connection_Name_EndA': 'Fixed',
                'Connection_X_EndA': initial_x,
                'Connection_Y_EndA': 0,
                'Connection_Z_EndA': -20,
                'Connection_Name_EndB': buoy_name,
                'Connection_X_EndB': 0,
                'Connection_Y_EndB': 0,
                'Connection_Z_EndB': 0,
                'UnstretchedLength': 4,
                'Stiffness': 6000,
            }
        )

    return {
        'buoys_data': buoys_data,
        'buoy_links_data': buoy_links_data,
    }


def _get_humpback_winch_buoy_data(inputs: Inputs) -> BuoyTypeData:
    return {
        'Stream': '=============================== BUOY STREAM ================================',
        'Name_buoy': HUMPBACK_WINCH_BUOY_NAME,
        'InitialPositionX': -35,
        'InitialPositionY': 0,
        'InitialPositionZ': -LINE_WINCH_LENGTH,
        'Mass': 1.42857142857143e-08,
        'Volume': 2.36933797909408e-08,
        'BulkModulus': 'Infinity',
        'Height': 0.2,
        'Drag_Area_X': 0,
        'Drag_Area_Y': 0,
        'Drag_Area_Z': 0,
        'Cd_X': 0,
        'Cd_Y': 0,
        'Cd_Z': 0,
        'Ca_X': 0,
        'Ca_Y': 0,
        'Ca_Z': 0,
    }


def _get_humpback_sling_buoy_data(inputs: Inputs) -> BuoyTypeData:
    return {
        'Stream': '=============================== BUOY STREAM ================================',
        'Name_buoy': HUMPBACK_SLING_BUOY_NAME,
        'InitialPositionX': -15,
        'InitialPositionY': 0,
        'InitialPositionZ': _get_VCMLink_unstretched_length(inputs=inputs) + 5,
        'Mass': 1.42857142857143e-08,
        'Volume': 2.36933797909408e-08,
        'BulkModulus': 'Infinity',
        'Height': 0.2,
        'Drag_Area_X': 0,
        'Drag_Area_Y': 0,
        'Drag_Area_Z': 0,
        'Cd_X': 0,
        'Cd_Y': 0,
        'Cd_Z': 0,
        'Ca_X': 0,
        'Ca_Y': 0,
        'Ca_Z': 0,
    }


def _get_vcm_link_data(inputs: Inputs) -> LinkTypeData:
    VCM = inputs['VCM']
    return {
        'Stream': '=============================== LINKS STREAM ================================',
        'Name_link': VCM_LINK_NAME,
        'Connection_Name_EndA': 'Fixed',
        'Connection_X_EndA': 0,
        'Connection_Y_EndA': 0,
        'Connection_Z_EndA': 0,
        'Connection_Name_EndB': VCM_NAME,
        'Connection_X_EndB': 0,
        'Connection_Y_EndB': 0,
        'Connection_Z_EndB': (VCM['F'] + VCM['B']) / 1000,
        'UnstretchedLength': _get_VCMLink_unstretched_length(inputs=inputs),
        'Stiffness': 1000000,
    }


def _get_VCMLink_unstretched_length(inputs: Inputs) -> float:
    analysis = inputs['analysis']
    VCM = inputs['VCM']
    return analysis['water_depth'] - ((VCM['A0'] + VCM['B']) / 1000)


def _get_humpback_sling_A_data(inputs: Inputs) -> LinkTypeData:
    return {
        'Stream': '=============================== LINKS STREAM ================================',
        'Name_link': HUMPBACK_SLING_A_NAME,
        'Connection_Name_EndA': _get_line_name(inputs=inputs),
        'Connection_X_EndA': 0,
        'Connection_Y_EndA': 0,
        'Connection_Z_EndA': 10,
        'Connection_Name_EndB': HUMPBACK_SLING_BUOY_NAME,
        'Connection_X_EndB': 0,
        'Connection_Y_EndB': 0,
        'Connection_Z_EndB': 0,
        'UnstretchedLength': 3,
        'Stiffness': 1000000,
    }


def _get_humpback_sling_B_data(inputs: Inputs) -> LinkTypeData:
    return {
        'Stream': '=============================== LINKS STREAM ================================',
        'Name_link': HUMPBACK_SLING_B_NAME,
        'Connection_Name_EndA': _get_line_name(inputs=inputs),
        'Connection_X_EndA': 0,
        'Connection_Y_EndA': 0,
        'Connection_Z_EndA': 13,
        'Connection_Name_EndB': HUMPBACK_SLING_BUOY_NAME,
        'Connection_X_EndB': 0,
        'Connection_Y_EndB': 0,
        'Connection_Z_EndB': 0,
        'UnstretchedLength': 3,
        'Stiffness': 1000000,
    }


def _get_humpback_link_data(inputs: Inputs) -> LinkTypeData:
    return {
        'Stream': '=============================== LINKS STREAM ================================',
        'Name_link': HUMPBACK_LINK_NAME,
        'Connection_Name_EndA': HUMPBACK_SLING_BUOY_NAME,
        'Connection_X_EndA': 0,
        'Connection_Y_EndA': 0,
        'Connection_Z_EndA': 0,
        'Connection_Name_EndB': HUMPBACK_WINCH_BUOY_NAME,
        'Connection_X_EndB': 0,
        'Connection_Y_EndB': 0,
        'Connection_Z_EndB': 0,
        'UnstretchedLength': _get_VCMLink_unstretched_length(inputs=inputs)
        - LINE_WINCH_LENGTH,
        'Stiffness': 1000000,
    }


def _get_environment_data(inputs: Inputs) -> EnvironmentData:
    VCM = inputs['VCM']
    analysis = inputs['analysis']
    flange_x = -VCM['C'] / 1000

    water_depth = analysis['water_depth']

    if VCM['seabed_profile_type'] == '0, 4, 8, 12m from flange':
        VCM_A12 = cast(float, VCM['A12'])
        return {
            'Stream': '=============================== ENVIRONMENT STREAM ================================',
            'Dist. Origin - 5m before flange [m]': flange_x + 5,
            'Dist. Origin - flange [m]': flange_x,
            'Dist. Origin - 5m (or 4m) after flange [m]': flange_x - 4,
            'Dist. Origin - 10m (or 8m) after flange [m]': flange_x - 8,
            'Dist. Origin - 50m (or 12m) after flange [m]': flange_x - 12,
            'Dist. Origin - 60m after flange [m]': flange_x - 60,
            'Z - 5m before flange [m]': -water_depth,
            'Z - flange [m]': -water_depth,
            'Z - 5m (or 4m) after flange [m]': -water_depth
            - (VCM['A45'] - VCM['A0']) / 1000,
            'Z - 10m (or 8m) after flange [m]': -water_depth
            - (VCM['A810'] - VCM['A0']) / 1000,
            'Z - 50m (or 12m) after flange [m]': -water_depth
            - (VCM_A12 - VCM['A0']) / 1000,
            'Z - 60m after flange [m]': -water_depth
            - (VCM_A12 - VCM['A0']) / 1000,
        }

    elif VCM['seabed_profile_type'] == '0, 5, 10m from flange':
        return {
            'Stream': '=============================== ENVIRONMENT STREAM ================================',
            'Dist. Origin - 5m before flange [m]': flange_x + 5,
            'Dist. Origin - flange [m]': flange_x,
            'Dist. Origin - 5m (or 4m) after flange [m]': flange_x - 5,
            'Dist. Origin - 10m (or 8m) after flange [m]': flange_x - 10,
            'Dist. Origin - 50m (or 12m) after flange [m]': flange_x - 50,
            'Dist. Origin - 60m after flange [m]': flange_x - 60,
            'Z - 5m before flange [m]': -water_depth,
            'Z - flange [m]': -water_depth,
            'Z - 5m (or 4m) after flange [m]': -water_depth
            - (VCM['A45'] - VCM['A0']) / 1000,
            'Z - 10m (or 8m) after flange [m]': -water_depth
            - (VCM['A810'] - VCM['A0']) / 1000,
            'Z - 50m (or 12m) after flange [m]': -water_depth
            - (VCM['A810'] - VCM['A0']) / 1000,
            'Z - 60m after flange [m]': -water_depth
            - (VCM['A810'] - VCM['A0']) / 1000,
        }

    else:
        raise InvalidSeabedProfileError
