# Internal imports
from model.data import ModelData
from .shared_types import Validation
from .create_validation import create_range_validation
from shared_types import ValidationCriteria


def distance_between_humpbacks_slings_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    humpback_sling_a = model_data['humbpack_sling_A']
    humpback_sling_b = model_data['humpback_sling_B']

    distance = abs(humpback_sling_a.EndAZ - humpback_sling_b.EndAZ)

    return {
        'name': 'distance_between_humpback_slings',
        'type': 'exact',
        'unit': 'm',
        'value': distance,
        'expected_value': criteria['expected_distance_between_humpback_slings'],
        'is_valid': bool(
            distance == criteria['expected_distance_between_humpback_slings']
        ),
        'tolerance': 0.01,
    }


def distance_between_humpback_and_br_end_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    br = model_data['bending_restrictor']
    humpback_sling_a = model_data['humbpack_sling_A']

    distance = abs(humpback_sling_a.EndAZ - br['cumulative_length'])

    return create_range_validation(
        name='distance_between_humpback_and_br_end',
        unit='m',
        lower_limit=criteria['min_distance_between_humpback_and_br_end'],
        value=distance,
        upper_limit=None,
    )
