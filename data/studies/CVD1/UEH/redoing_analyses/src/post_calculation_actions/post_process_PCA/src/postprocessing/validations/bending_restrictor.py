# Internal imports
from model.data import ModelData
from .create_validation import create_range_validation
from .shared_types import Validation
from shared_types import ValidationCriteria
from .utils import get_period_to_validate_dynamic_model


def bending_restrictor_bending_moment_percentage_validation(
    model_data: ModelData,
    criteria: ValidationCriteria,
) -> Validation:
    OrcFxAPI = model_data['OrcFxAPI']
    model = model_data['model']
    line = model_data['line']

    if model.state == OrcFxAPI.ModelState.InStaticState:
        # Static analysis
        max_bending_moment_from_orcaflex = max(
            line.RangeGraph(
                varName='Bend Moment',
                arclengthRange=_get_br_arclength_range(model_data),
            ).Mean
        )
    else:
        # Dynamic analysis
        max_bending_moment_from_orcaflex = max(
            line.RangeGraph(
                varName='Bend Moment',
                arclengthRange=_get_br_arclength_range(model_data),
                period=get_period_to_validate_dynamic_model(
                    model=model_data['model'],
                    OrcFxAPI=OrcFxAPI,
                ),
            ).Max
        )

    if model_data['annulus_condition'] == 'Flooded':
        bm_at_locking_bending_radius = criteria[
            'bending_restrictor_flooded_annulus_bending_moment_at_locking_bending_radius'
        ]
    elif model_data['annulus_condition'] == 'Dry':
        bm_at_locking_bending_radius = criteria[
            'bending_restrictor_dry_annulus_bending_moment_at_locking_bending_radius'
        ]
    else:
        # UEH lines
        bm_at_locking_bending_radius = criteria[
            'bending_restrictor_dry_annulus_bending_moment_at_locking_bending_radius'
        ]

    bending_moment = max(
        abs(max_bending_moment_from_orcaflex) - bm_at_locking_bending_radius, 0
    )

    percentage = (
        bending_moment / criteria['max_bending_restrictor_bending_moment']
    )

    return create_range_validation(
        name='bending_restrictor_bending_moment_percentage',
        unit=None,
        lower_limit=None,
        value=percentage,
        upper_limit=criteria[
            'max_bending_restrictor_bending_moment_percentage'
        ],
    )


def bending_restrictor_shear_force_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    OrcFxAPI = model_data['OrcFxAPI']
    model = model_data['model']
    line = model_data['line']

    if model.state == OrcFxAPI.ModelState.InStaticState:
        max_shear_force = max(
            line.RangeGraph(
                varName='Shear Force',
                arclengthRange=_get_br_arclength_range(model_data),
            ).Mean
        )

    else:
        # Dynamic heave up analysis
        max_shear_force = max(
            line.RangeGraph(
                varName='Shear Force',
                arclengthRange=_get_br_arclength_range(model_data),
                period=get_period_to_validate_dynamic_model(
                    model=model_data['model'],
                    OrcFxAPI=OrcFxAPI,
                ),
            ).Max
        )

    return create_range_validation(
        name='bending_restrictor_shear_force',
        unit='kN',
        lower_limit=None,
        value=abs(max_shear_force),
        upper_limit=abs(criteria['max_bending_restrictor_shear_force'] or 0),
    )


def _get_br_arclength_range(model_data: ModelData):
    OrcFxAPI = model_data['OrcFxAPI']
    br = model_data['bending_restrictor']

    return OrcFxAPI.arSpecifiedSections(br['start_section'], br['end_section'])
