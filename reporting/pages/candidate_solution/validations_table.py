# External imports
import OrcFxAPI  # type: ignore
from typing import TypedDict, List, Tuple, Dict, Any, Union, Final
from dash import dash_table  # type: ignore
import pandas as pd

# Internal imports
from DVCModel import DVCModel, ValidationStatus

# Constants
DEFAULT_COLOR: str = 'rgb(255, 255, 255)'
SUCCESS_COLOR: str = 'rgb(0, 255, 0)'
FAILURE_COLOR: str = 'rgb(255, 0, 0)'
WARNING_COLOR: str = 'rgb(255, 255, 0)'


class Validation(TypedDict):
    value: float
    status: ValidationStatus


class ValidationRow(TypedDict):
    description: str
    static_value: Union[float, str, None]
    dynamic_value: Union[float, str, None]
    static_status: ValidationStatus
    dynamic_status: ValidationStatus


class StyleCondition(TypedDict):
    if_: Dict[str, str]
    backgroundColor: str
    color: str


VALIDATIONS_DESCRIPTIONS: Final[List[str]] = [
    'Tração no flange do MCV Fx [kN]',
    'Cortante no flange do MCV Fz[kN]',
    'Momento fletor no flange do MCV My [kN⋅m]',
    'Força cortante na vértebra [kN]',
    'Momento fletor na vértebra [kN⋅m]',
    '% do momento admissível da vértebra',
    'Mínimo Raio de Curvatura [m]',
]


def validations_table(
    dvc_model: DVCModel,
) -> dash_table.DataTable:
    model = dvc_model.GetModel()
    if model.state == OrcFxAPI.ModelState.InStaticState:
        raise ValueError(
            'Model is in static state. Please run the dynamic analysis first.'
        )

    dynamic_results = dvc_model.GetResults()
    dynamic_validations = dvc_model.ValidateResults(dynamic_results)

    static_results = dvc_model.GetStaticResults()
    static_validations = dvc_model.ValidateResults(static_results)

    data: List[ValidationRow] = []

    vcm_static_envelope = static_validations['vcm_envelope']
    vcm_static_br = static_validations['bending_restrictor']
    vcm_static_tension = (
        vcm_static_envelope['tension_force'] if vcm_static_envelope else None
    )
    vcm_static_shear = (
        vcm_static_envelope['shear_force'] if vcm_static_envelope else None
    )
    br_static_shear_force = (
        vcm_static_br['shear_force'] if vcm_static_br else None
    )
    vcm_static_bending_moment = (
        vcm_static_envelope['bending_moment'] if vcm_static_envelope else None
    )
    br_static_bending_moment = (
        vcm_static_br['bending_moment'] if vcm_static_br else None
    )
    line_static_min_bending_radius = static_validations[
        'line_minimum_bending_radius'
    ]

    # Dynamic
    vcm_dynamic_envelope = dynamic_validations['vcm_envelope']
    vcm_dynamic_br = dynamic_validations['bending_restrictor']
    vcm_dynamic_tension = (
        vcm_dynamic_envelope['tension_force'] if vcm_dynamic_envelope else None
    )
    vcm_dynamic_shear = (
        vcm_dynamic_envelope['shear_force'] if vcm_dynamic_envelope else None
    )
    br_dynamic_shear_force = (
        vcm_dynamic_br['shear_force'] if vcm_dynamic_br else None
    )
    vcm_dynamic_bending_moment = (
        vcm_dynamic_envelope['bending_moment'] if vcm_dynamic_envelope else None
    )
    br_dynamic_bending_moment = (
        vcm_dynamic_br['bending_moment'] if vcm_dynamic_br else None
    )
    line_dynamic_min_bending_radius = dynamic_validations[
        'line_minimum_bending_radius'
    ]

    def _info_from_maybe_val(
        val: Union[Validation, None],
    ) -> Tuple[Union[float, str], ValidationStatus]:
        if val is None:
            return '-', 'success'

        rounded = round(val['value'], 2)
        return rounded, val['status']

    for description in VALIDATIONS_DESCRIPTIONS:
        if description == 'Tração no flange do MCV Fx [kN]':
            static_value, static_status = _info_from_maybe_val(
                vcm_static_tension
            )
            dynamic_value, dynamic_status = _info_from_maybe_val(
                vcm_dynamic_tension
            )
            data.append(
                {
                    'description': description,
                    'static_value': static_value,
                    'dynamic_value': dynamic_value,
                    'static_status': static_status,
                    'dynamic_status': dynamic_status,
                }
            )

        elif description == 'Cortante no flange do MCV Fz[kN]':
            static_value, static_status = _info_from_maybe_val(vcm_static_shear)
            dynamic_value, dynamic_status = _info_from_maybe_val(
                vcm_dynamic_shear
            )
            data.append(
                {
                    'description': description,
                    'static_value': static_value,
                    'dynamic_value': dynamic_value,
                    'static_status': static_status,
                    'dynamic_status': dynamic_status,
                }
            )

        elif description == 'Momento fletor no flange do MCV My [kN⋅m]':
            static_value, static_status = _info_from_maybe_val(
                vcm_static_bending_moment
            )
            dynamic_value, dynamic_status = _info_from_maybe_val(
                vcm_dynamic_bending_moment
            )
            data.append(
                {
                    'description': description,
                    'static_value': static_value,
                    'dynamic_value': dynamic_value,
                    'static_status': static_status,
                    'dynamic_status': dynamic_status,
                }
            )

        elif description == 'Força cortante na vértebra [kN]':
            static_value, static_status = _info_from_maybe_val(
                br_static_shear_force
            )
            dynamic_value, dynamic_status = _info_from_maybe_val(
                br_dynamic_shear_force
            )
            data.append(
                {
                    'description': description,
                    'static_value': static_value,
                    'dynamic_value': dynamic_value,
                    'static_status': static_status,
                    'dynamic_status': dynamic_status,
                }
            )

        elif description == 'Momento fletor na vértebra [kN⋅m]':
            static_value, static_status = _info_from_maybe_val(
                br_static_bending_moment
            )
            dynamic_value, dynamic_status = _info_from_maybe_val(
                br_dynamic_bending_moment
            )
            data.append(
                {
                    'description': description,
                    'static_value': static_value,
                    'dynamic_value': dynamic_value,
                    'static_status': static_status,
                    'dynamic_status': dynamic_status,
                }
            )

        elif description == '% do momento admissível da vértebra':
            _static_value, static_status = _info_from_maybe_val(
                br_static_bending_moment
            )
            _dynamic_value, dynamic_status = _info_from_maybe_val(
                br_dynamic_bending_moment
            )

            def _get_static_percentage():
                if br_static_bending_moment is None:
                    return None

                raw = (
                    br_static_bending_moment['value']
                    / br_static_bending_moment['upper_limit']
                )
                return round(raw * 100, 2)

            def _get_dynamic_percentage():
                if br_dynamic_bending_moment is None:
                    return None

                raw = (
                    br_dynamic_bending_moment['value']
                    / br_dynamic_bending_moment['upper_limit']
                )
                return round(raw * 100, 2)

            data.append(
                {
                    'description': description,
                    'static_value': _get_static_percentage(),
                    'dynamic_value': _get_dynamic_percentage(),
                    'static_status': static_status,
                    'dynamic_status': dynamic_status,
                }
            )

        elif description == 'Mínimo Raio de Curvatura [m]':
            static_value, static_status = _info_from_maybe_val(
                line_static_min_bending_radius
            )
            dynamic_value, dynamic_status = _info_from_maybe_val(
                line_dynamic_min_bending_radius
            )
            data.append(
                {
                    'description': description,
                    'static_value': static_value,
                    'dynamic_value': dynamic_value,
                    'static_status': static_status,
                    'dynamic_status': dynamic_status,
                }
            )

        else:
            raise ValueError(f'Invalid description: {description}')

    df = pd.DataFrame(data)

    style_conditions: List[Dict[str, Any]] = []

    status_colors: List[Tuple[ValidationStatus, str]] = [
        ('success', SUCCESS_COLOR),
        ('failure', FAILURE_COLOR),
        ('warning', WARNING_COLOR),
    ]

    for status, color in status_colors:
        style_conditions.append(
            {
                'if': {
                    'filter_query': '{static_status} = "' + status + '"',
                    'column_id': 'static_value',
                },
                'backgroundColor': color,
                'color': 'black',
            }
        )

    for status, color in status_colors:
        style_conditions.append(
            {
                'if': {
                    'filter_query': '{dynamic_status} = "' + status + '"',
                    'column_id': 'dynamic_value',
                },
                'backgroundColor': color,
                'color': 'black',
            }
        )

    columns: List[Dict[str, str]] = [
        {'name': 'Carregamento estático/dinâmico', 'id': 'description'},
        {'name': 'Estático', 'id': 'static_value'},
        {'name': 'Dinâmico', 'id': 'dynamic_value'},
    ]

    table = dash_table.DataTable(
        data=df.to_dict('records'),  # type: ignore
        columns=columns,
        style_data={'backgroundColor': DEFAULT_COLOR, 'textAlign': 'center'},
        style_header={
            'backgroundColor': 'lightgrey',
            'fontWeight': 'bold',
            'textAlign': 'center',
        },
        style_data_conditional=style_conditions,
        style_cell={'padding': '10px'},
        style_as_list_view=True,
    )

    return table
