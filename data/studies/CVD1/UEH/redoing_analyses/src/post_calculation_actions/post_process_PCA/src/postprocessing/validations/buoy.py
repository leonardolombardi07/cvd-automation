# External imports
from typing import List
from collections import Counter

# Internal imports
from model.data import ModelData
from .create_validation import create_range_validation
from .shared_types import Validation
from shared_types import ValidationCriteria


def distance_between_buoy_grabs_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    grab_positions = get_buoy_grabs_min_distances_to_vcm_flange(
        model_data=model_data
    )

    distances = [
        abs(grab_positions[i] - grab_positions[j])
        for i in range(len(grab_positions))
        for j in range(i + 1, len(grab_positions))
    ]

    return create_range_validation(
        name='distance_between_buoy_grabs',
        unit='m',
        lower_limit=criteria['min_distance_between_buoy_grabs'],
        value=min(distances),
        upper_limit=None,
    )


def number_of_buoys_per_grab_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    buoys = model_data['used_buoys']

    # We have to count the number of buoys per grab (with same distance to vcm flange)
    buoys_per_grab = Counter(
        [buoys['min_distance_to_vcm_flange'] for buoys in buoys]
    ).values()

    return create_range_validation(
        name='number_of_buoys_per_grab',
        unit=None,
        lower_limit=None,
        value=max(buoys_per_grab),
        upper_limit=criteria['max_number_of_buoys_per_grab'],
    )


def buoys_submerged_mass_per_grab_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    buoys = model_data['used_buoys']

    grab_positions = get_buoy_grabs_min_distances_to_vcm_flange(
        model_data=model_data
    )

    # We have to sum the submerged masses of buoys in the same position
    submerged_masses_per_grab = [
        sum(
            [
                buoys['submerged_mass']
                for buoys in buoys
                if buoys['min_distance_to_vcm_flange']
                == min_distance_to_vcm_flange
            ]
        )
        for min_distance_to_vcm_flange in grab_positions
    ]

    return create_range_validation(
        name='buoys_submerged_mass_per_grab',
        unit='m',
        lower_limit=None,
        value=max(submerged_masses_per_grab),
        upper_limit=criteria['max_buoys_submerged_mass_per_grab'],
    )


def distance_between_buoys_and_vcm_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    grab_positions = get_buoy_grabs_min_distances_to_vcm_flange(
        model_data=model_data
    )

    return create_range_validation(
        name='distance_between_buoys_and_vcm',
        unit='m',
        lower_limit=criteria['min_distance_between_buoys_and_vcm_flange'],
        value=min(grab_positions),
        upper_limit=None,
    )


def distance_between_buoys_and_br_end_validation(
    model_data: ModelData, criteria: ValidationCriteria
) -> Validation:
    line = model_data['line']
    br = model_data['bending_restrictor']

    grab_positions = get_buoy_grabs_min_distances_to_vcm_flange(
        model_data=model_data
    )

    if model_data['analysis_type'] == 'CVD1a':
        total_line_length = line.CumulativeLength[-1]
        br_min_distance_to_vcm_flange = (
            total_line_length - br['cumulative_length'] + br['length']
        )
    else:
        br_min_distance_to_vcm_flange = br['cumulative_length']

    distances_to_br_end = [
        abs(buoy_min_distance_to_vcm_flange - br_min_distance_to_vcm_flange)
        for buoy_min_distance_to_vcm_flange in grab_positions
    ]

    return create_range_validation(
        name='distance_between_buoys_and_br_end',
        unit='m',
        lower_limit=criteria['min_distance_between_buoys_and_br_end'],
        value=min(distances_to_br_end),
        upper_limit=None,
    )


def get_buoy_grabs_min_distances_to_vcm_flange(
    model_data: ModelData,
) -> List[float]:
    buoys = model_data['used_buoys']
    return list(set([buoys['min_distance_to_vcm_flange'] for buoys in buoys]))
