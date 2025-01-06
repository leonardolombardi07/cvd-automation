# External imports
import xlwings as xw  # type: ignore
from typing import Literal, cast, Any, Union, TypedDict
import logging

# Internal imports
from ...shared_types import (
    Inputs,
    ValidationCriteria,
    BendingStiffnessInputs,
    BendingRestrictorInputs,
    AdapterInputs,
    VesselName,
)
from ...utils import get_vessel_avaliable_buoys

logger = logging.getLogger(name=__name__)


def extract_inputs_from_workbook(
    workbook_absolute_path: str,
) -> Inputs:
    logger.info('Getting inputs from workbook...')

    with xw.App(visible=True) as app:
        try:
            wb = cast(xw.Book, app.books[workbook_absolute_path])
        except KeyError:
            wb = xw.Book(workbook_absolute_path)

        input_sht = cast(xw.Sheet, wb.sheets['INPUT'])
        bspp_sht = cast(xw.Sheet, wb.sheets['BSPP'])
        line_type = _get_excel_line_type_name(sht=input_sht)

        input_sht_v = _create_less_verbose_get_value(sht=input_sht)

        end_fitting_length: float = input_sht_v(f'{line_type}_Connec_Length')
        end_fitting_od: float = input_sht_v(f'{line_type}_Connec_OD')

        bending_restrictor_length = cast(
            Union[float, None], input_sht_v(f'{line_type}_BR_Length')
        )
        adapter_length: Union[float, None] = input_sht_v(
            f'{line_type}_Adap_Length'
        )

        def _get_bending_restrictor_end_position() -> Union[float, None]:
            return sum(
                [
                    end_fitting_length,
                    bending_restrictor_length or 0,
                    adapter_length or 0,
                ]
            )

        def _get_bending_restrictor_inputs() -> (
            Union[BendingRestrictorInputs, None]
        ):
            is_using_br = bool(input_sht_v(f'{line_type}_BR_Tag'))
            if is_using_br is False:
                return None

            br_inputs: BendingRestrictorInputs = {
                'document_tag': input_sht_v(f'{line_type}_BR_Tag'),
                'document_rev': _get_rev(input_sht_v('O23')),
                'outside_diameter': input_sht_v(f'{line_type}_BR_OD'),
                'weight_in_air': input_sht_v(f'{line_type}_BR_WAir'),
                'weight_in_water': input_sht_v(f'{line_type}_BR_WWater'),
                'total_free_length': cast(float, bending_restrictor_length),
                'locking_bending_radius': input_sht_v(f'{line_type}_BR_LockBR'),
                **_get_bending_moment_at_locking_bending_radius(
                    bspp_sht=bspp_sht,
                    line_type=line_type,
                ),
            }

            return br_inputs

        def _safe_get_adapter_od() -> float:
            try:
                val = input_sht_v(f'{line_type}_Adap_OD')
            except Exception:  # Old spreadsheet
                return end_fitting_od

            if type(val) is float or type(val) is int:
                return float(val)

            raise ValueError(f'Unexpected value for adapter OD: {val}')

        def _get_adapter_inputs() -> Union[AdapterInputs, None]:
            is_using_adapter = input_sht_v(f'{line_type}_Adap_Use') == 'Yes'
            if is_using_adapter:
                return {
                    'document_tag': input_sht_v(f'{line_type}_Adap_Tag'),
                    'document_rev': _get_rev(input_sht_v('O40')),
                    'weight_in_air': input_sht_v(f'{line_type}_Adap_WAir'),
                    'weight_in_water': input_sht_v(f'{line_type}_Adap_WWater'),
                    'length': cast(float, adapter_length),
                    'outside_diameter': _safe_get_adapter_od(),
                }

            return None

        vessel_name: VesselName = input_sht_v('Vessel')
        return {
            'project': {
                'analysis_id': input_sht_v('Document_Number'),
                'project_title': input_sht_v('Document_Title'),
                'technical_report_tag': input_sht_v('TechReport_Number'),
                'technical_report_rev': _get_rev(
                    input_sht_v('TechReport_Revision')
                ),
            },
            'analysis': {
                'analysis_type': _get_analysis_type(input_sht=input_sht),
                'DPM': input_sht_v('DPM'),
                'limiting_Hs': input_sht_v('DynHeaveUp'),
                'vessel_buoys': vessel_name,
                'vessel_to_issue_report': input_sht_v('Vessel_Report'),
                'water_depth': input_sht_v('WaterDepth'),
            },
            'line': {
                'document_tag': input_sht_v(f'{line_type}_Tag'),
                'document_rev': _get_rev(input_sht_v('O9')),
                'type': line_type,
                'manufacturer': input_sht_v(f'{line_type}_Manufacturer'),
                'internal_diameter': input_sht_v(f'{line_type}_ID'),
                'outside_diameter': input_sht_v(f'{line_type}_OD'),
                'weight_in_air_empty': input_sht_v(f'{line_type}_WAir_Empty'),
                'weight_in_air_full': input_sht_v(f'{line_type}_WAir_Full'),
                'weight_in_water_empty': input_sht_v(
                    f'{line_type}_WWater_Empty'
                ),
                'weight_in_water_full': input_sht_v(f'{line_type}_WWater_Full'),
                'bending_stiffness': input_sht_v(f'{line_type}_BS'),
                'axial_stiffness': input_sht_v(f'{line_type}_AS'),
                'content_density': input_sht_v(f'{line_type}_ContentDensity'),
                'installation_condition': input_sht_v(
                    f'{line_type}_InstallCond'
                ),
            },
            'bending_restrictor': _get_bending_restrictor_inputs(),
            'end_fitting': {
                'document_tag': input_sht_v(f'{line_type}_Connec_Tag'),
                'document_rev': _get_rev(input_sht_v('O32')),
                'weight_in_air': input_sht_v(f'{line_type}_Connec_WAir'),
                'weight_in_water': input_sht_v(f'{line_type}_Connec_WWater'),
                'length': end_fitting_length,
                'outside_diameter': input_sht_v(f'{line_type}_Connec_OD'),
            },
            'adapter': _get_adapter_inputs(),
            'VCM': {
                'document_tag': input_sht_v('MCV_Drawing'),
                'document_rev': _get_rev(input_sht_v('MCV_Revision')),
                'alpha': input_sht_v('MCV_Alpha'),
                'seabed_profile_type': input_sht_v('MCV_ProfileType'),
                'A0': input_sht_v('MCV_A0'),
                'A45': input_sht_v('MCV_A45'),
                'A810': input_sht_v('MCV_A810'),
                'A12': input_sht_v('MCV_A12'),
                'B': input_sht_v('MCV_B'),
                'C': input_sht_v('MCV_C'),
                'D': input_sht_v('MCV_D'),
                'E': input_sht_v('MCV_E'),
                'F': input_sht_v('MCV_F'),
                'G': input_sht_v('MCV_G'),
                'H': input_sht_v('MCV_H'),
                'weight_in_water': input_sht_v('MCV_WWater'),
                'weight_in_air': input_sht_v('MCV_WAir'),
            },
            'bending_stiffness': _get_bending_stiffness(
                wb=wb,
                input_sht=input_sht,
            ),
            'validation_criteria': _get_validation_criteria_from_input_sheet(
                input_sht=input_sht,
                bending_restrictor_end_position=_get_bending_restrictor_end_position(),
            ),
            'available_buoys': get_vessel_avaliable_buoys(
                vessel_name=vessel_name
            ),
            'available_deadweights': [
                {'mass': 0.12, 'max_per_position': 3},
            ],
        }


def _get_bending_stiffness(
    wb: xw.Book, input_sht: xw.Sheet
) -> Union[BendingStiffnessInputs, None]:
    line_type = _get_excel_line_type_name(sht=input_sht)

    if line_type == 'UEH':
        return None

    bs_sht = cast(xw.Sheet, wb.sheets[f'BS_{line_type}'])
    sht_v = _create_less_verbose_get_value(sht=bs_sht)

    return {
        'dry_annulus': {
            'curvature': sht_v('C20:C270'),
            'bending_moment': sht_v('D20:D270'),
        },
        'flooded_annulus': {
            'curvature': sht_v('G20:G270'),
            'bending_moment': sht_v('H20:H270'),
        },
    }


class BendingMomentAtLockingBendingRadiusReturn(TypedDict):
    dry_annulus_bending_moment_at_locking_bending_radius: float
    flooded_annulus_bending_moment_at_locking_bending_radius: float


def _get_bending_moment_at_locking_bending_radius(
    bspp_sht: xw.Sheet,
    line_type: 'InputsLineTypeName',
) -> BendingMomentAtLockingBendingRadiusReturn:
    if line_type == 'PO':
        dry_address = 'E9'
        flooded_address = 'I9'

    elif line_type == 'UEH':
        dry_address = 'M9'
        flooded_address = 'M9'

    elif line_type == 'AN':
        dry_address = 'Q9'
        flooded_address = 'U9'

    else:
        raise ValueError(f'Unexpected line type: {line_type}')

    dry_val = cast(
        float,
        bspp_sht.range(dry_address).value,  # type: ignore
    )
    flooded_val = cast(
        float,
        bspp_sht.range(flooded_address).value,  # type: ignore
    )

    return {
        'dry_annulus_bending_moment_at_locking_bending_radius': dry_val,
        'flooded_annulus_bending_moment_at_locking_bending_radius': flooded_val,
    }


def _get_rev(val: Any):
    if val is None:
        return ''
    return str(val)


def _get_validation_criteria_from_input_sheet(
    input_sht: xw.Sheet,
    bending_restrictor_end_position: Union[float, None],
) -> ValidationCriteria:
    sht_v = _create_less_verbose_get_value(sht=input_sht)
    line_type = _get_excel_line_type_name(sht=input_sht)

    return {
        # VCM
        'max_vcm_rotation_2_angle': 0.5,
        'max_vcm_flange_tension_force': sht_v('D36'),
        'max_vcm_flange_shear_force': sht_v('D37'),
        'max_vcm_flange_bending_moment': sht_v('D38'),
        # Line
        'line_minimum_bending_radius': sht_v(f'{line_type}_MBR'),
        'min_line_vertical_seabed_clearance': 0.5,
        # Bending Restrictor
        'max_bending_restrictor_bending_moment': sht_v(
            f'{line_type}_BR_AllowBM'
        ),
        'max_bending_restrictor_bending_moment_percentage': 0.8,
        'max_bending_restrictor_shear_force': _safe_get_br_max_shear_force(
            input_sht=input_sht
        ),
        'bending_restrictor_end_position': bending_restrictor_end_position,
        # Buoys
        'min_distance_between_buoy_positions': 3,
        'max_number_of_buoys_per_position': 2,
        'max_buoys_submerged_mass_per_position': 2000,
        'min_distance_between_buoys_and_vcm_flange': 3,
        'min_distance_between_buoys_and_br_end': 0.1,
        # Deadweights
        'max_deadweights_mass_per_position': 0.24,
        'min_distance_between_deadweight_positions': 0.5,
        'min_distance_between_deadweights_and_vcm_flange': 3,
        'min_distance_between_deadweights_and_br_end': 0.1,
        # Humpback
        'expected_distance_between_humpback_slings': 3,
        'min_distance_between_humpback_and_br_end': 0.2,
    }


InputsLineTypeName = Literal['PO', 'AN', 'UEH']


def _get_excel_line_type_name(sht: xw.Sheet) -> InputsLineTypeName:
    sht_v = _create_less_verbose_get_value(sht)

    if sht_v('PO_LineVector') == 'Yes':
        return 'PO'

    elif sht_v('AN_LineVector') == 'Yes':
        return 'AN'

    elif sht_v('UEH_LineVector') == 'Yes':
        return 'UEH'

    else:
        raise ValueError(
            'This seems an error. Make sure to specify a line type on the Excel file.'
        )


def _get_analysis_type(
    input_sht: xw.Sheet,
):
    sht_v = _create_less_verbose_get_value(sht=input_sht)

    sheet_analysis_type = cast(
        Literal['CVD1 (or DCVD2)', 'CVD2 (or DCVD1)'], sht_v('Analysis_Type')
    )

    # Convert to CVD1a or CVD2a
    if sheet_analysis_type == 'CVD1 (or DCVD2)':
        return 'CVD1a'
    elif sheet_analysis_type == 'CVD2 (or DCVD1)':
        return 'CVD2a'
    else:
        raise ValueError(f'Unexpected analysis type: {sheet_analysis_type}')


def _safe_get_br_max_shear_force(input_sht: xw.Sheet):
    sht_v = _create_less_verbose_get_value(input_sht)
    line_type = _get_excel_line_type_name(sht=input_sht)

    try:
        # New spreadsheet
        return sht_v(f'{line_type}_BR_AllowSF')
    except Exception:
        return sht_v('N30')


def _create_less_verbose_get_value(sht: xw.Sheet):
    def get_value(cell: str):
        return cast(
            Any,
            sht.range(cell).value,  # type: ignore
        )

    return get_value
