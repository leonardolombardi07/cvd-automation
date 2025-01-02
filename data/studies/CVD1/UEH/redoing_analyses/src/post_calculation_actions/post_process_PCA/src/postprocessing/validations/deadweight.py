# External imports
from typing import List

# Internal imports
from model.data import ModelData
from .shared_types import Validation
from .create_validation import create_range_validation
from shared_types import ValidationCriteria


def distance_between_deadweight_grabs_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    grab_positions = get_deadweight_grabs_distances_to_vcm_flange(
        model_data=model_data
    )

    distances = [
        abs(grab_positions[i] - grab_positions[j])
        for i in range(len(grab_positions))
        for j in range(i + 1, len(grab_positions))
    ]

    return create_range_validation(
        name='distance_between_deadweight_grabs',
        unit='m',
        lower_limit=criteria['min_distance_between_deadweight_grabs'],
        value=min(distances),
        upper_limit=None,
    )


def deadweights_weight_per_grab_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    deadweights = model_data['used_deadweights']

    grab_positions = get_deadweight_grabs_distances_to_vcm_flange(
        model_data=model_data
    )

    # We have to sum the mass of deadweights in the same position
    weights_per_grab = [
        sum(
            [
                deadweight['mass']
                for deadweight in deadweights
                if deadweight['distance_to_vcm_flange']
                == distance_to_vcm_flange
            ]
        )
        for distance_to_vcm_flange in grab_positions
    ]

    return create_range_validation(
        name='deadweights_weight_per_grab',
        unit='te',
        lower_limit=None,
        value=max(weights_per_grab),
        upper_limit=criteria['max_deadweights_mass_per_grab'],
    )


def distance_between_deadweight_and_vcm_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    grab_positions = get_deadweight_grabs_distances_to_vcm_flange(
        model_data=model_data
    )

    return create_range_validation(
        name='distance_between_deadweight_and_vcm',
        unit='m',
        lower_limit=criteria['min_distance_between_deadweights_and_vcm_flange'],
        value=min(grab_positions),
        upper_limit=None,
    )


def distance_between_deadweights_and_br_end_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    line = model_data['line']
    br = model_data['bending_restrictor']

    grab_positions = get_deadweight_grabs_distances_to_vcm_flange(
        model_data=model_data
    )

    if model_data['analysis_type'] == 'CVD1a':
        total_line_length = line.CumulativeLength[-1]
        br_distance_to_vcm_flange = (
            total_line_length - br['cumulative_length'] + br['length']
        )
    else:
        br_distance_to_vcm_flange = br['cumulative_length']

    distances_to_br_end = [
        abs(deadweight_z - br_distance_to_vcm_flange)
        for deadweight_z in grab_positions
    ]

    return create_range_validation(
        name='distance_between_deadweights_and_br_end',
        unit='m',
        lower_limit=criteria['min_distance_between_deadweights_and_br_end'],
        value=min(distances_to_br_end),
        upper_limit=None,
    )


def get_deadweight_grabs_distances_to_vcm_flange(
    model_data: ModelData,
) -> List[float]:
    deadweights = model_data['used_deadweights']
    return list(
        set(
            [deadweight['distance_to_vcm_flange'] for deadweight in deadweights]
        )
    )
