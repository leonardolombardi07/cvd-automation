# External imports
from typing import cast, Literal, TypedDict, List, Union

# Internal imports
from model.data import ModelData
from .shared_types import Validation, ValidationFunction
from .create_validation import create_range_validation
from .utils import get_period_to_validate_dynamic_model
from shared_types import ValidationCriteria


EQSB_A0_TOLERANCE = 0.01


def get_VCM_flange_position(model_data: ModelData):
    line = model_data['line']

    def get_position_result(varName: str):
        oe = _get_vcm_flange_end_as_object_extra(model_data)

        return cast(
            float,
            line.StaticResult(varName, oe)  # type: ignore
        )

    return (
        get_position_result('X'),
        get_position_result('Y'),
        get_position_result('Z')
    )


def vcm_EQSB_A0_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
    '''Leo: It was hard to find out how to get the VCM bottom position with OrcaFlex API.
    So I'm considering that by adjusting the VCM A0, we also adjust the distance from the lowest VCM point to the soil (aka A-F) as well.'''
    model = model_data['model']
    value = model.environment.WaterDepth + \
        get_VCM_flange_position(model_data)[2]
    expected_value = criteria['vcm_A0']

    return {
        'name': 'vcm_EQSB_A0',
        'type': 'exact',
        'unit': 'm',
        'value': value,
        'expected_value': expected_value,
        'tolerance': EQSB_A0_TOLERANCE,
        'is_valid': bool(abs(value - expected_value) <= EQSB_A0_TOLERANCE),
    }


def vcm_rotation_2_angle_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
    vcm = model_data['vcm']

    return create_range_validation(
        name='vcm_rotation_2_angle',
        unit='deg',
        lower_limit=-criteria['max_vcm_rotation_2_angle'],
        value=vcm.StaticResult('Rotation 2'),
        upper_limit=+criteria['max_vcm_rotation_2_angle'],
    )


VCMFlangeLoadVarName = Literal[
    'End Ex force',  # Shear force
    'End Ez force',  # Tension force
    'End Ey moment'  # Bending moment
]


def get_vcm_flange_loads_validations(
        model_data: ModelData,
        criteria: ValidationCriteria
) -> List[ValidationFunction]:
    OrcFxAPI = model_data['OrcFxAPI']
    model = model_data['model']
    line = model_data['line']
    line_end_oe = _get_vcm_flange_end_as_object_extra(model_data)

    if model.state == OrcFxAPI.ModelState.InStaticState:
        dynamic_flange_loads = None
    else:
        dynamic_flange_loads = _get_dynamic_vcm_flange_loads(
            model_data=model_data,
        )

    def _get_value_for_case(
            varName: VCMFlangeLoadVarName
    ):
        if dynamic_flange_loads == None:
            # Static analysis
            return abs(
                line.StaticResult(
                    varNames=varName,
                    objectExtra=line_end_oe
                )
            )

        else:
            # Dynamic Analysis
            return dynamic_flange_loads[varName]

    def _abs_or_none(val: Union[float, None]):
        return abs(val) if val is not None else None

    def vcm_flange_tension_force_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
        return create_range_validation(
            name='vcm_flange_tension_force',
            unit='kN',
            lower_limit=None,
            value=_get_value_for_case('End Ez force'),
            upper_limit=_abs_or_none(
                criteria['max_vcm_flange_tension_force']),
        )

    def vcm_flange_shear_force_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
        return create_range_validation(
            name='vcm_flange_shear_force',
            unit='kN',
            lower_limit=None,
            value=_get_value_for_case('End Ex force'),
            upper_limit=_abs_or_none(
                criteria['max_vcm_flange_shear_force']),
        )

    def vcm_flange_bending_moment_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
        return create_range_validation(
            name='vcm_flange_bending_moment',
            unit='kN.m',
            lower_limit=None,
            value=_get_value_for_case('End Ey moment'),
            upper_limit=_abs_or_none(
                criteria['max_vcm_flange_bending_moment']),
        )

    return [
        vcm_flange_tension_force_validation,
        vcm_flange_shear_force_validation,
        vcm_flange_bending_moment_validation
    ]


def _get_vcm_flange_end_as_object_extra(
        model_data: ModelData,
):
    OrcFxAPI = model_data['OrcFxAPI']
    return OrcFxAPI.oeEndB if model_data['analysis_type'] == 'CVD1a' else OrcFxAPI.oeEndA


DynamicFlangeLoads = TypedDict('DynamicFlangeLoads', {
    'End Ex force': float,  # Shear force
    'End Ez force': float,  # Tension force
    'End Ey moment': float  # Bending moment
})


def _get_dynamic_vcm_flange_loads(
        model_data: ModelData,
) -> DynamicFlangeLoads:
    OrcFxAPI = model_data['OrcFxAPI']
    line = model_data['line']
    line_end_oe = _get_vcm_flange_end_as_object_extra(model_data)

    stats = line.LinkedStatistics(
        varNames=['End Ey moment'],
        period=get_period_to_validate_dynamic_model(
            model=model_data['model'],
            OrcFxAPI=OrcFxAPI,
        ),
        objectExtra=_get_vcm_flange_end_as_object_extra(
            model_data)
    )

    bending_moment_query_results = stats.Query(
        varName='End Ey moment',
        linkedVarName='End Ey moment'
    )

    max_bm = bending_moment_query_results.ValueAtMax
    min_bm = bending_moment_query_results.ValueAtMin
    max_bm_in_abs = max(
        abs(max_bm),
        abs(min_bm)
    )

    max_bm_time = bending_moment_query_results.TimeOfMax
    min_bm_time = bending_moment_query_results.TimeOfMin
    time_of_max_bm_in_abs = max_bm_time if max_bm_in_abs == abs(
        max_bm) else min_bm_time

    shear_force, tension_force = line.TimeHistory(
        varNames=['End Ex force', 'End Ez force'],
        period=OrcFxAPI.SpecifiedPeriod(
            FromTime=time_of_max_bm_in_abs, ToTime=time_of_max_bm_in_abs),
        objectExtra=line_end_oe
    )[0]

    return {
        'End Ex force': cast(float, shear_force),
        'End Ez force': cast(float, tension_force),
        'End Ey moment': cast(float, max_bm_in_abs)
    }
