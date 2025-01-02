# Internal imports
from .shared_types import Validation, ValidationCriteria
from model.data import get_annulus_condition, ModelData


def annulus_condition_validation(model_data: ModelData, criteria: ValidationCriteria) -> Validation:
    model_annulus_condition = model_data['annulus_condition']
    expected_annulus_condition = get_annulus_condition(
        config_number=model_data['config_number'],
        analysis_type=model_data['analysis_type'],
        line_manufacturer=criteria['line_manufacturer'],
        line_type=model_data['line_type']
    )

    return {
        "name": "annulus_condition",
        "type": "exact",
        "unit": None,
        "expected_value": expected_annulus_condition,
        "value": model_annulus_condition,
        "is_valid": bool(
            model_annulus_condition == expected_annulus_condition
        ),
        "tolerance": 0,
    }
