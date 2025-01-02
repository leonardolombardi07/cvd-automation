# External imports
import OrcFxAPI  # type: ignore
from typing import TypedDict, Union, List, Literal

# Internal imports
from ..shared_types import (
    AnalysisType,
    ValidationCriteria,
    Number,
    Results,
    ExtractedOrcaflexResults,
)
from .orcaflex_results import (
    extract_range_graph_result,
    ExtractedRangeGraphResult,
    extract_time_history_result,
    ArcLengthRange,
    ObjectExtra,
)
from ..utils import (
    get_line,
    get_line_type,
    get_bending_restrictor_data,
    get_analysis_type,
    get_annulus_condition,
)
from .line_min_vertical_seabed_clearance import (
    get_line_min_vertical_seabed_clearance,
)
from .vcm_rotation_2 import get_vcm_rotation_2

# Reexports
from .line_min_vertical_seabed_clearance import *  # noqa: F403
from .vcm_rotation_2 import *  # noqa: F403


class BendingRestrictorBendingMomentData(TypedDict):
    dry_annulus_bending_moment_at_locking_bending_radius: Number
    flooded_annulus_bending_moment_at_locking_bending_radius: Number


def get_results(
    model: OrcFxAPI.Model,
    # TODO: get the bending moment at locking bending radius
    # from the model
    # LLO: currently, I found that the value used on the spreadsheet
    # is slightly different from the one found on the model
    # So we need to validate this before doing the refactoring
    br_bending_moment_data: Union[BendingRestrictorBendingMomentData, None],
) -> Results:
    analysis_type = get_analysis_type(
        model=model,
    )
    annulus_condition = get_annulus_condition(
        model=model,
    )
    orcaflex_results = _extract_orcaflex_results(
        model=model,
        analysis_type=analysis_type,
    )

    def _get_line_minimum_bending_radius() -> Number:
        if model.state == OrcFxAPI.ModelState.InStaticState:
            return 1 / max(orcaflex_results['line_curvature_rg']['y_static'])

        return 1 / max(orcaflex_results['line_curvature_rg']['y_max'])

    def _get_bending_restrictor_validations_max_shear_force() -> (
        Union[Number, None]
    ):
        if orcaflex_results['bending_restrictor_shear_force_rg'] is None:
            return None

        if model.state == OrcFxAPI.ModelState.InStaticState:
            return max(
                orcaflex_results['bending_restrictor_shear_force_rg'][
                    'y_static'
                ]
            )

        return max(
            orcaflex_results['bending_restrictor_shear_force_rg']['y_max']
        )

    def _get_bending_restrictor_validations_max_bending_moment() -> (
        Union[Number, None]
    ):
        if orcaflex_results['bending_restrictor_bending_moment_rg'] is None:
            return None

        def _get_br_bending_moment_at_locking_bending_radius() -> (
            Union[float, None]
        ):
            if br_bending_moment_data is None:
                return None

            dry_bm = br_bending_moment_data[
                'dry_annulus_bending_moment_at_locking_bending_radius'
            ]
            flooded_bm = br_bending_moment_data[
                'flooded_annulus_bending_moment_at_locking_bending_radius'
            ]

            if annulus_condition is None:
                # UEH, dry_annulus == flooded_annulus
                return dry_bm

            elif annulus_condition == 'Dry':
                return dry_bm

            elif annulus_condition == 'Flooded':
                return flooded_bm

            else:
                raise ValueError(
                    f'Unexpected annulus_condition: {annulus_condition}'
                )

        br_bending_moment_at_locking_bending_radius = (
            _get_br_bending_moment_at_locking_bending_radius()
        )

        if br_bending_moment_at_locking_bending_radius is None:
            raise ValueError(
                'br_bending_moment_at_locking_bending_radius is required to calculate bending_restrictor_max_bending_moment'
            )

        if model.state == OrcFxAPI.ModelState.InStaticState:
            max_bending_moment = max(
                orcaflex_results['bending_restrictor_bending_moment_rg'][
                    'y_static'
                ]
            )

        else:
            max_bending_moment = max(
                orcaflex_results['bending_restrictor_bending_moment_rg'][
                    'y_max'
                ]
            )

        return max_bending_moment - br_bending_moment_at_locking_bending_radius

    analysis_type = get_analysis_type(
        model=model,
    )
    vcm_flange_bending_moment_th = orcaflex_results[
        'vcm_flange_bending_moment_th'
    ]
    vcm_flange_shear_force_th = orcaflex_results['vcm_flange_shear_force_th']
    vcm_flange_tension_force_th = orcaflex_results[
        'vcm_flange_tension_force_th'
    ]

    max_abs_bending_moment = max(
        vcm_flange_bending_moment_th['y'],
        key=abs,
    )

    time_index_of_max_abs_bending_moment = vcm_flange_bending_moment_th[
        'y'
    ].index(max_abs_bending_moment)

    shear_force_at_max_abs_bending_moment_time = vcm_flange_shear_force_th['y'][
        time_index_of_max_abs_bending_moment
    ]

    tension_force_at_max_abs_bending_moment_time = vcm_flange_tension_force_th[
        'y'
    ][time_index_of_max_abs_bending_moment]

    # LLO: We need to multiply some values by -1 to keep
    # results consistent with Petrobras reference system
    factor_to_multiply_bm = -1
    factor_to_multiply_sf = -1 if analysis_type == 'CVD1a' else 1
    factor_to_multiply_tf = +1

    return {
        'line_minimum_bending_radius': _get_line_minimum_bending_radius(),
        'line_min_vertical_seabed_clearance': get_line_min_vertical_seabed_clearance(
            model=model,
            analysis_type=analysis_type,
        ),
        'vcm_rotation_2': get_vcm_rotation_2(
            model=model,
        ),
        'vcm_envelope': {
            'bending_moment': factor_to_multiply_bm * max_abs_bending_moment,
            'shear_force': factor_to_multiply_sf
            * shear_force_at_max_abs_bending_moment_time,
            'tension_force': factor_to_multiply_tf
            * tension_force_at_max_abs_bending_moment_time,
        },
        'bending_restrictor_max_shear_force': _get_bending_restrictor_validations_max_shear_force(),
        'bending_restrictor_max_bending_moment': _get_bending_restrictor_validations_max_bending_moment(),
        'orcaflex': orcaflex_results,
    }


def _extract_orcaflex_results(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
) -> ExtractedOrcaflexResults:
    line = get_line(
        model=model,
    )

    vcm_flange_object_extra: ObjectExtra = {
        'node': 'EndA' if analysis_type == 'CVD2a' else 'EndB',
    }

    br_data = get_bending_restrictor_data(
        model=model,
    )

    def _get_bending_restrictor_validations_arc_length_range() -> (
        Union[ArcLengthRange, None]
    ):
        if br_data is None:
            return None

        return {
            'type': 'Specified Sections',
            'from_section': br_data['start_section'],
            'to_section': br_data['end_section'],
        }

    br_arc_length_range = _get_bending_restrictor_validations_arc_length_range()

    def _get_bending_restrictor_validations_bending_moment_rg() -> (
        Union[ExtractedRangeGraphResult, None]
    ):
        if br_arc_length_range is None:
            return None

        return extract_range_graph_result(
            model=model,
            result_to_extract={
                'type': 'RangeGraph',
                'object_name': line.Name,
                'variable_name': 'Bend moment',
                'arc_length_range': br_arc_length_range,
            },
        )

    def _get_bending_restrictor_validations_shear_force_rg() -> (
        Union[ExtractedRangeGraphResult, None]
    ):
        if br_arc_length_range is None:
            return None

        return extract_range_graph_result(
            model=model,
            result_to_extract={
                'type': 'RangeGraph',
                'object_name': line.Name,
                'variable_name': 'Shear force',
                'arc_length_range': br_arc_length_range,
            },
        )

    line_x_rg = extract_range_graph_result(
        model=model,
        result_to_extract={
            'type': 'RangeGraph',
            'object_name': line.Name,
            'variable_name': 'X',
        },
    )

    line_z_rg = extract_range_graph_result(
        model=model,
        result_to_extract={
            'type': 'RangeGraph',
            'object_name': line.Name,
            'variable_name': 'Z',
        },
    )

    line_vertical_seabed_clearance_rg = extract_range_graph_result(
        model=model,
        result_to_extract={
            'type': 'RangeGraph',
            'object_name': line.Name,
            'variable_name': 'Vertical seabed clearance',
        },
    )

    line_curvature_rg = extract_range_graph_result(
        model=model,
        result_to_extract={
            'type': 'RangeGraph',
            'object_name': line.Name,
            'variable_name': 'Curvature',
        },
    )

    vcm_flange_bending_moment_th = extract_time_history_result(
        model=model,
        result_to_extract={
            'type': 'TimeHistory',
            'object_name': line.Name,
            'variable_name': 'End Ey moment',
            'object_extra': vcm_flange_object_extra,
        },
    )

    vcm_flange_shear_force_th = extract_time_history_result(
        model=model,
        result_to_extract={
            'type': 'TimeHistory',
            'object_name': line.Name,
            'variable_name': 'End Ex force',
            'object_extra': vcm_flange_object_extra,
        },
    )

    vcm_flange_tension_force_th = extract_time_history_result(
        model=model,
        result_to_extract={
            'type': 'TimeHistory',
            'object_name': line.Name,
            'variable_name': 'End Ez force',
            'object_extra': vcm_flange_object_extra,
        },
    )

    return {
        'line_x_rg': line_x_rg,
        'line_z_rg': line_z_rg,
        'line_vertical_seabed_clearance_rg': line_vertical_seabed_clearance_rg,
        'line_curvature_rg': line_curvature_rg,
        'bending_restrictor_bending_moment_rg': _get_bending_restrictor_validations_bending_moment_rg(),
        'bending_restrictor_shear_force_rg': _get_bending_restrictor_validations_shear_force_rg(),
        'vcm_flange_bending_moment_th': vcm_flange_bending_moment_th,
        'vcm_flange_shear_force_th': vcm_flange_shear_force_th,
        'vcm_flange_tension_force_th': vcm_flange_tension_force_th,
    }


Unit = Union[Literal['m', 'kN', 'kN.m', 'te', 'deg'], None]


ValidationStatus = Literal[
    'success',
    'failure',
    'warning',
]


class BaseRangeValidation(TypedDict):
    type: Literal['range']
    unit: Unit
    status: ValidationStatus


class IntervalRangeValidation(BaseRangeValidation):
    lower_limit: float
    value: float
    upper_limit: float


class LowerLimitRangeValidation(BaseRangeValidation):
    lower_limit: float
    value: float
    upper_limit: None


class UpperLimitRangeValidation(BaseRangeValidation):
    lower_limit: None
    value: float
    upper_limit: float


RangeValidation = Union[
    LowerLimitRangeValidation,
    IntervalRangeValidation,
    UpperLimitRangeValidation,
]


class VCMEnvelopeValidations(TypedDict):
    bending_moment: UpperLimitRangeValidation
    shear_force: UpperLimitRangeValidation
    tension_force: UpperLimitRangeValidation


class BendingRestrictorValidations(TypedDict):
    bending_moment: UpperLimitRangeValidation

    # LLO: Sometimes we don't have shear force validation data
    shear_force: Union[UpperLimitRangeValidation, None]


class Validations(TypedDict):
    is_valid_model: bool

    line_minimum_bending_radius: LowerLimitRangeValidation
    line_min_vertical_seabed_clearance: LowerLimitRangeValidation

    # LLO: Do not validate bending restrictor values if there's no
    # bending restrictor
    bending_restrictor: Union[BendingRestrictorValidations, None]

    # LLO: currently we do not validate VCM envelope if line type is UEH
    vcm_envelope: Union[VCMEnvelopeValidations, None]

    # LLO: do not validate VCM rotation if dynamic heave-up
    vcm_rotation_2: Union[IntervalRangeValidation, None]


def validate_results(
    model: OrcFxAPI.Model,
    results: Results,
    validation_criteria: ValidationCriteria,
) -> Validations:
    line = get_line(
        model=model,
    )
    line_type = get_line_type(
        line=line,
    )

    def _get_bending_restrictor_validations() -> (
        Union[BendingRestrictorValidations, None]
    ):
        max_bm = results['bending_restrictor_max_bending_moment']
        max_shear_force = results['bending_restrictor_max_shear_force']
        if max_bm is None or max_shear_force is None:
            # LLO: This means there's no bending restrictor
            return None

        max_allowable_bm = validation_criteria[
            'max_bending_restrictor_bending_moment'
        ]
        if max_allowable_bm is None:
            raise ValueError(
                'Found bending restrictor results but no validation criteria for bending restrictor bending moment',
                'Please provide validation criteria for bending restrictor bending moment',
            )

        def _get_br_bending_moment_validation() -> UpperLimitRangeValidation:
            max_percentage = validation_criteria[
                'max_bending_restrictor_bending_moment_percentage'
            ]

            def _get_max_bm_status() -> ValidationStatus:
                percentage = max_bm / max_allowable_bm
                if 0 < percentage < max_percentage:
                    return 'warning'
                elif percentage <= 0:
                    return 'success'
                else:
                    return 'failure'

            return {
                'type': 'range',
                'unit': 'kN.m',
                'lower_limit': None,
                'value': max_bm,
                'upper_limit': max_allowable_bm * max_percentage,
                'status': _get_max_bm_status(),
            }

        def _get_br_shear_force_validation() -> (
            Union[UpperLimitRangeValidation, None]
        ):
            if not validation_criteria['max_bending_restrictor_shear_force']:
                # If we don't have this data, assume the validation is valid
                return None

            return _get_upper_limit_range_validation(
                unit='kN',
                value=max_shear_force,
                upper_limit=validation_criteria[
                    'max_bending_restrictor_shear_force'
                ],
            )

        return {
            'bending_moment': _get_br_bending_moment_validation(),
            'shear_force': _get_br_shear_force_validation(),
        }

    def _get_vcm_rotation_2_validation() -> (
        Union[IntervalRangeValidation, None]
    ):
        if model.state != OrcFxAPI.ModelState.InStaticState:
            # Completed or paused
            return None

        return _get_interval_range_validation(
            unit='deg',
            lower_limit=-validation_criteria['max_vcm_rotation_2_angle'],
            value=results['vcm_rotation_2'],
            upper_limit=validation_criteria['max_vcm_rotation_2_angle'],
        )

    def _get_vcm_envelope() -> Union[VCMEnvelopeValidations, None]:
        if line_type == 'UEH':
            return None

        max_allowable_bm = validation_criteria['max_vcm_flange_bending_moment']
        max_allowable_sf = validation_criteria['max_vcm_flange_shear_force']
        max_allowable_tf = validation_criteria['max_vcm_flange_tension_force']

        if (
            max_allowable_bm is None
            or max_allowable_sf is None
            or max_allowable_tf is None
        ):
            raise ValueError(
                'Validation criteria for VCM envelope bending moment, shear force and tension force are required'
            )

        # LLO: Validations expect the results to have the correct
        # sign convention (according to Petrobras reference system)
        max_allowable_bm = abs(max_allowable_bm)
        max_allowable_sf = abs(max_allowable_sf)
        max_allowable_tf = abs(max_allowable_tf)

        return {
            'bending_moment': _get_upper_limit_range_validation(
                unit='kN.m',
                value=results['vcm_envelope']['bending_moment'],
                upper_limit=max_allowable_bm,
            ),
            'shear_force': _get_upper_limit_range_validation(
                unit='kN',
                value=results['vcm_envelope']['shear_force'],
                upper_limit=max_allowable_sf,
            ),
            'tension_force': _get_upper_limit_range_validation(
                unit='kN',
                value=results['vcm_envelope']['tension_force'],
                upper_limit=max_allowable_tf,
            ),
        }

    line_minimum_bending_radius = _get_lower_limit_range_validation(
        unit='m',
        lower_limit=validation_criteria['line_minimum_bending_radius'],
        value=results['line_minimum_bending_radius'],
    )

    line_min_vertical_seabed_clearance = _get_lower_limit_range_validation(
        unit='m',
        lower_limit=validation_criteria['min_line_vertical_seabed_clearance'],
        value=results['line_min_vertical_seabed_clearance'],
    )
    vcm_rotation_2 = _get_vcm_rotation_2_validation()
    vcm_envelope = _get_vcm_envelope()

    bending_restrictor = _get_bending_restrictor_validations()
    br_max_bending_moment = (
        bending_restrictor['bending_moment']
        if bending_restrictor is not None
        else None
    )
    br_max_shear_force = (
        bending_restrictor['shear_force']
        if bending_restrictor is not None
        else None
    )

    vcm_envelope_bending_moment = (
        vcm_envelope['bending_moment'] if vcm_envelope is not None else None
    )
    vcm_envelope_shear_force = (
        vcm_envelope['shear_force'] if vcm_envelope is not None else None
    )
    vcm_envelope_tension_force = (
        vcm_envelope['tension_force'] if vcm_envelope is not None else None
    )

    def is_valid_model() -> bool:
        validations: List[Union[RangeValidation, None]] = [
            line_minimum_bending_radius,
            line_min_vertical_seabed_clearance,
            br_max_bending_moment,
            br_max_shear_force,
            vcm_rotation_2,
            vcm_envelope_bending_moment,
            vcm_envelope_shear_force,
            vcm_envelope_tension_force,
        ]

        for validation in validations:
            if validation is None:
                # Assume that if the validation is None, it is valid
                continue

            if validation['status'] != 'success':
                return False

        return True

    return {
        'is_valid_model': is_valid_model(),
        'line_minimum_bending_radius': line_minimum_bending_radius,
        'line_min_vertical_seabed_clearance': line_min_vertical_seabed_clearance,
        'vcm_rotation_2': vcm_rotation_2,
        'bending_restrictor': bending_restrictor,
        'vcm_envelope': vcm_envelope,
    }


def _get_lower_limit_range_validation(
    unit: Unit,
    lower_limit: float,
    value: float,
) -> LowerLimitRangeValidation:
    return {
        'type': 'range',
        'unit': unit,
        'lower_limit': lower_limit,
        'value': value,
        'upper_limit': None,
        'status': 'success' if value >= lower_limit else 'failure',
    }


def _get_upper_limit_range_validation(
    unit: Unit,
    value: float,
    upper_limit: float,
) -> UpperLimitRangeValidation:
    return {
        'type': 'range',
        'unit': unit,
        'lower_limit': None,
        'value': value,
        'upper_limit': upper_limit,
        'status': 'success' if value <= upper_limit else 'failure',
    }


def _get_interval_range_validation(
    unit: Unit,
    lower_limit: float,
    value: float,
    upper_limit: float,
) -> IntervalRangeValidation:
    return {
        'type': 'range',
        'unit': unit,
        'lower_limit': lower_limit,
        'value': value,
        'upper_limit': upper_limit,
        'status': 'success'
        if lower_limit <= value <= upper_limit
        else 'failure',
    }
