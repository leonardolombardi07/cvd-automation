# External imports
from typing import TypedDict, Callable, Literal, List, Optional, Union, Any

# Internal imports
from .ValidationName import ValidationName
from model.data import ModelData
from shared_types import ValidationCriteria


Unit = Union[
    Literal["m", "kN", "kN.m", "te", "deg"],
    None
]

ValidationLimit = Optional[float]

ValidationType = Literal["exact", "range"]


class BaseValidation(TypedDict):
    name: ValidationName
    type: ValidationType
    unit: Unit
    is_valid: bool


class RangeValidation(BaseValidation):
    lower_limit: ValidationLimit
    value: float
    upper_limit: ValidationLimit


ExactValidationValue = Union[
    float,
    List[float],
    str,
    None,
    bool,
    Any,
    # TODO: we should find a way to infer any value here
    # and understand that value should be equal to expected_value
]


class ExactValidation(BaseValidation):
    value: ExactValidationValue
    expected_value: ExactValidationValue
    tolerance: float


Validation = Union[
    RangeValidation,
    ExactValidation
]


ValidationFunction = Callable[[
    ModelData,
    ValidationCriteria,
],
    Validation
]
