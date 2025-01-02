# Internal imports
from model.data import ModelData
from utils.logger import get_logger
from .shared_types import Validation, ValidationLimit, Unit
from .create_validation import create_range_validation
from .utils import get_period_to_validate_dynamic_model
from shared_types import ValidationCriteria


logger = get_logger(name=__name__)


def line_MBR_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
    OrcFxAPI = model_data['OrcFxAPI']
    model = model_data['model']
    line = model_data['line']

    if model.state == OrcFxAPI.ModelState.InStaticState:
        max_curvature = max(
            line.RangeGraph('Curvature').Mean
        )

    else:
        # Dynamic heave up analysis
        max_curvature = max(
            line.RangeGraph(
                varName='Curvature',
                period=get_period_to_validate_dynamic_model(
                    model=model_data['model'],
                    OrcFxAPI=OrcFxAPI,
                )
            ).Max
        )

    return create_range_validation(
        name='line_MBR',
        unit='m',
        lower_limit=criteria['line_minimum_bending_radius'],
        value=1/max_curvature,
        upper_limit=None,
    )


def line_distance_to_seabed_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
    OrcFxAPI = model_data['OrcFxAPI']

    unit: Unit = 'm'
    lower_limit: ValidationLimit = criteria['min_line_vertical_seabed_clearance']
    upper_limit = None

    line = model_data['line']

    # Enough to valid on static state, as the heave-up only pulls the line up
    period = OrcFxAPI.PeriodNum.StaticState

    if model_data['analysis_type'] == 'CVD2a':
        arc_lengths = list(
            line.RangeGraph(
                varName='X',
                period=period,
            ).X
        )
        line_Xs = list(
            line.RangeGraph(
                varName='X',
                period=period,
            ).Mean
        )

        humpback_sling_B = model_data['humpback_sling_B']

        humpback_middle_X = humpback_sling_B.StaticResult('End B X')
        # Find the closest corresponding arclength for given X
        humpback_middle_arclength = arc_lengths[
            line_Xs.index(
                min(
                    line_Xs,
                    key=lambda x: abs(x - humpback_middle_X)
                )
            )
        ]

        humpback_middle_vertical_seabed_clearance = line.StaticResult(
            varNames='Vertical Seabed Clearance',
            objectExtra=OrcFxAPI.oeArcLength(
                humpback_middle_arclength))

        mcv_flange_arclength = 0
        mcv_flange_vertical_seabed_clearance = line.StaticResult(
            varNames='Vertical Seabed Clearance',
            objectExtra=OrcFxAPI.oeArcLength(
                mcv_flange_arclength))

        min_vertical_seabed_clearance_between_humpback_middle_and_mcv_flange = min(
            humpback_middle_vertical_seabed_clearance,
            mcv_flange_vertical_seabed_clearance
        )

        line_vertical_seabed_clearances = list(
            line.RangeGraph(
                varName='Vertical Seabed Clearance',
                period=period,
                arclengthRange=OrcFxAPI.arSpecifiedArclengths(
                    mcv_flange_arclength,
                    humpback_middle_arclength
                )
            ).Mean
        )
        min_vertical_seabed_clearance_between_humpback_middle_and_mcv_flange = min(
            line_vertical_seabed_clearances)

        min_vertical_seabed_clearance = min(
            humpback_middle_vertical_seabed_clearance,
            mcv_flange_vertical_seabed_clearance,
            min_vertical_seabed_clearance_between_humpback_middle_and_mcv_flange
        )

        return create_range_validation(
            name='line_distance_to_seabed',
            unit=unit,
            lower_limit=lower_limit,
            value=min_vertical_seabed_clearance,
            upper_limit=upper_limit,
        )

    # CVD1a
    min_vertical_seabed_clearance = min(
        line.RangeGraph(
            varName='Vertical Seabed Clearance',
            period=period,
        ).Mean
    )

    return create_range_validation(
        name='line_distance_to_seabed',
        unit=unit,
        lower_limit=lower_limit,
        value=min_vertical_seabed_clearance,
        upper_limit=upper_limit,
    )
