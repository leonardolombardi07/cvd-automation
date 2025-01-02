# Internal imports
from .shared_types import Validation, ValidationName, Unit, ValidationLimit


def create_range_validation(
    name: ValidationName,
    unit: Unit,
    lower_limit: ValidationLimit,
    value: float,
    upper_limit: ValidationLimit,
) -> Validation:
    is_valid = bool(
        (True if lower_limit == None else value >= lower_limit) and
        (True if upper_limit == None else value <= upper_limit)
    )

    return {
        "name": name,
        "type": "range",
        "unit": unit,
        "lower_limit": lower_limit,
        "value": value,
        "upper_limit": upper_limit,
        "is_valid": is_valid,
    }
