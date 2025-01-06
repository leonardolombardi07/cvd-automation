# External imports
import math
from typing import List, Set, Union

# Internal imports
from ..shared_types import Number, Chromosome
from .shared_types import ComponentPositionProbability
from DVCModel import (
    AvaliableBuoy,
    AvaliableDeadweight,
    ConfigurationBuoy,
    ConfigurationDeadweight,
    ConfigurationBuoyPosition,
)


def get_valid_positions(
    current_config: Chromosome,
    min_position: int,
    max_position: int,
    min_distance_between_buoy_positions: int,
    min_distance_between_deadweight_positions: int,
) -> List[int]:
    """Get valid positions respecting all distance constraints"""
    buoy_positions: Set[int] = set()
    for buoy in current_config['buoys']:
        if isinstance(buoy[0], tuple):
            buoy_positions.add(buoy[0][0])
            buoy_positions.add(buoy[0][1])
        else:
            buoy_positions.add(buoy[0])

    deadweight_positions: Set[int] = {
        deadweight[0] for deadweight in current_config['deadweights']
    }

    valid_positions: List[int] = []

    for pos in range(min_position, max_position + 1):
        # Check if position respects minimum distance from buoys
        buoy_distance_valid = all(
            abs(pos - buoy_pos) == 0
            or abs(pos - buoy_pos) >= min_distance_between_buoy_positions
            for buoy_pos in buoy_positions
        )

        # Check if position respects minimum distance from deadweights
        deadweight_distance_valid = all(
            abs(pos - dw_pos) == 0
            or abs(pos - dw_pos) >= min_distance_between_deadweight_positions
            for dw_pos in deadweight_positions
        )

        # Position is valid if it respects both distance constraints
        if buoy_distance_valid and deadweight_distance_valid:
            valid_positions.append(pos)

    return valid_positions


def check_mass_per_position(
    position: int,
    current_config: Chromosome,
    new_mass: Number,
    max_mass_per_position: Number,
) -> bool:
    current_deadweight_mass = sum(
        dw[1] for dw in current_config['deadweights'] if dw[0] == position
    )
    return (current_deadweight_mass + new_mass) <= max_mass_per_position


def check_submerged_mass_per_position(
    position: ConfigurationBuoyPosition,
    current_config: Chromosome,
    new_mass: Number,
    max_submerged_mass_per_position: Number,
) -> bool:
    current_buoy_mass = sum(
        buoy[1]
        for buoy in current_config['buoys']
        if (isinstance(buoy[0], int) and buoy[0] == position)
        or (isinstance(buoy[0], tuple) and buoy[0][0] == position)
    )
    return (current_buoy_mass + new_mass) <= max_submerged_mass_per_position


def check_components_per_position(
    position: int,
    current_config: Chromosome,
    available_buoys: List[AvaliableBuoy],
    available_deadweights: List[AvaliableDeadweight],
) -> bool:
    """Check if adding component respects maximum components per position"""
    avaliable_components: List[
        Union[
            AvaliableBuoy,
            AvaliableDeadweight,
        ]
    ] = [
        *available_buoys,
        *available_deadweights,
    ]

    used_components: List[
        Union[
            ConfigurationBuoy,
            ConfigurationDeadweight,
        ]
    ] = [
        *current_config['buoys'],
        *current_config['deadweights'],
    ]

    used_components_at_position = [
        c
        for c in used_components
        if (isinstance(c[0], int) and c[0] == position)
        or (isinstance(c[0], tuple) and c[0][0] == position)
    ]

    if len(used_components_at_position) == 0:
        return True

    INFINITY = 10_000_000
    min_max_per_position = INFINITY

    for component in used_components_at_position:
        for available_component in avaliable_components:
            if (
                'mass' in available_component
                and available_component['mass'] == component[1]
            ):
                min_max_per_position = min(
                    min_max_per_position,
                    available_component['max_per_position'],
                )

            elif (
                'submerged_mass' in available_component
                and available_component['submerged_mass'] == component[1]
            ):
                min_max_per_position = min(
                    min_max_per_position,
                    available_component['max_per_position'],
                )

    if min_max_per_position == INFINITY:
        raise ValueError('No component found in available components')

    count_components_at_position = len(used_components_at_position) + 1
    if count_components_at_position >= min_max_per_position:
        return False

    return True


def get_buoy_position_probabilities(
    min_position: int,
    max_position: int,
) -> List[ComponentPositionProbability]:
    FREQUENCY_MAP = {
        3: 6,
        4: 4,
        5: 4,
        6: 6,
        7: 3,
        8: 2,
        9: 3,
        10: 1,
        11: 1,
        12: 1,
        13: 1,
    }
    sum_of_frequencies = sum(FREQUENCY_MAP.values())

    def _calculate_probability(position: int) -> float:
        try:
            return FREQUENCY_MAP[position] / sum_of_frequencies

        except KeyError:
            # Estimate probability based on the closest known position
            closest_position = min(
                FREQUENCY_MAP.keys(),
                key=lambda x: abs(x - position),
            )
            return FREQUENCY_MAP[closest_position] / sum_of_frequencies

    return [
        {
            'position': position,
            'probability': _calculate_probability(position),
        }
        for position in range(min_position, max_position + 1)
    ]


def get_deadweight_position_probabilities(
    min_position: int,
    max_position: int,
) -> List[ComponentPositionProbability]:
    def _calculate_probability(position: int) -> float:
        # Exponential decay
        decay_constant = 1 / (max_position - min_position)
        return math.exp(-decay_constant * position)

    return [
        {
            'position': position,
            'probability': _calculate_probability(position),
        }
        for position in range(min_position, max_position + 1)
    ]
