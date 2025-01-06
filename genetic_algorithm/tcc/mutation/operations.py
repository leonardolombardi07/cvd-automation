# External imports
from typing import List, Tuple
import random
from copy import deepcopy

# Internal imports
from ..shared_types import (
    Chromosome,
    Number,
)
from .shared_types import ComponentPositionProbability
from DVCModel import (
    AvaliableBuoy,
    AvaliableDeadweight,
)
from .utils import (
    get_valid_positions,
    check_mass_per_position,
    check_submerged_mass_per_position,
    check_components_per_position,
)


def change_buoy_position(
    chromosome: Chromosome,
    min_position: int,
    max_position: int,
    min_distance_between_buoy_positions: int,
    min_distance_between_deadweight_positions: int,
    position_probabilities: List[ComponentPositionProbability],
    double_grab_probability: float,
) -> Chromosome:
    """Mutate a single buoy position"""
    mutated = deepcopy(chromosome)
    if len(mutated['buoys']) == 0:
        return mutated

    buoy_index = random.randrange(
        start=0,
        stop=len(mutated['buoys']),
        step=1,
    )

    valid_positions = get_valid_positions(
        current_config=mutated,
        min_position=min_position,
        max_position=max_position,
        min_distance_between_buoy_positions=min_distance_between_buoy_positions,
        min_distance_between_deadweight_positions=min_distance_between_deadweight_positions,
    )

    if len(valid_positions) == 0:
        return mutated

    new_position = _choose_random_position(
        valid_positions=valid_positions,
        position_probabilities=position_probabilities,
    )

    # Decide if this should be a double grab buoy
    if random.random() < double_grab_probability:
        new_position = _generate_double_grab_position(new_position)

    mutated['buoys'][buoy_index] = (
        new_position,
        mutated['buoys'][buoy_index][1],
    )
    return mutated


def change_deadweight_position(
    chromosome: Chromosome,
    min_position: int,
    max_position: int,
    min_distance_between_buoy_positions: int,
    min_distance_between_deadweight_positions: int,
    position_probabilities: List[ComponentPositionProbability],
) -> Chromosome:
    """Mutate a single deadweight position"""

    mutated = deepcopy(chromosome)
    if len(mutated['deadweights']) == 0:
        return mutated

    dw_index = random.randrange(
        start=0,
        stop=len(mutated['deadweights']),
        step=1,
    )
    valid_positions = get_valid_positions(
        current_config=mutated,
        min_position=min_position,
        max_position=max_position,
        min_distance_between_buoy_positions=min_distance_between_buoy_positions,
        min_distance_between_deadweight_positions=min_distance_between_deadweight_positions,
    )

    if len(valid_positions) == 0:
        return mutated

    new_position = _choose_random_position(
        valid_positions=valid_positions,
        position_probabilities=position_probabilities,
    )

    mutated['deadweights'][dw_index] = (
        new_position,
        mutated['deadweights'][dw_index][1],
    )
    return mutated


def change_buoy_submerged_mass(
    chromosome: Chromosome,
    available_buoys: List[AvaliableBuoy],
    available_deadweights: List[AvaliableDeadweight],
    max_submerged_mass_per_position: Number,
) -> Chromosome:
    """Mutate a single buoy's mass"""

    mutated = deepcopy(chromosome)
    if len(mutated['buoys']) == 0:
        return mutated

    buoy_index = random.randrange(
        start=0,
        stop=len(mutated['buoys']),
        step=1,
    )
    position = mutated['buoys'][buoy_index][0]

    avaliable_submerged_masses = [
        b['submerged_mass']
        for b in available_buoys
        if check_submerged_mass_per_position(
            position=position,
            current_config=mutated,
            new_mass=b['submerged_mass'],
            max_submerged_mass_per_position=max_submerged_mass_per_position,
        )
        and check_components_per_position(
            position=position if isinstance(position, int) else position[0],
            current_config=mutated,
            available_buoys=available_buoys,
            available_deadweights=available_deadweights,
        )
    ]

    if len(avaliable_submerged_masses) == 0:
        return mutated

    new_mass = _choose_random_submerged_mass(
        avaliable_submerged_masses=avaliable_submerged_masses,
    )
    mutated['buoys'][buoy_index] = (mutated['buoys'][buoy_index][0], new_mass)
    return mutated


def change_deadweight_mass(
    chromosome: Chromosome,
    available_buoys: List[AvaliableBuoy],
    available_deadweights: List[AvaliableDeadweight],
    max_mass_per_position: Number,
) -> Chromosome:
    """Mutate a single deadweight's mass"""
    mutated = deepcopy(chromosome)
    if len(mutated['deadweights']) == 0:
        return mutated

    dw_index = random.randrange(
        start=0,
        stop=len(mutated['deadweights']),
        step=1,
    )
    position = mutated['deadweights'][dw_index][0]

    avaliable_masses = [
        d['mass']
        for d in available_deadweights
        if check_mass_per_position(
            position=position,
            current_config=mutated,
            new_mass=d['mass'],
            max_mass_per_position=max_mass_per_position,
        )
        and check_components_per_position(
            position=position,
            current_config=mutated,
            available_buoys=available_buoys,
            available_deadweights=available_deadweights,
        )
    ]

    if len(avaliable_masses) == 0:
        return mutated

    new_mass = _choose_random_mass(
        avaliable_masses=avaliable_masses,
    )
    mutated['deadweights'][dw_index] = (position, new_mass)
    return mutated


def remove_buoy(chromosome: Chromosome) -> Chromosome:
    """Remove a single random buoy"""
    mutated = deepcopy(chromosome)
    if len(mutated['buoys']) == 0:
        return mutated

    buoy_index = random.randrange(
        start=0,
        stop=len(mutated['buoys']),
        step=1,
    )
    mutated['buoys'].pop(buoy_index)
    return mutated


def remove_deadweight(chromosome: Chromosome) -> Chromosome:
    """Remove a single random deadweight"""
    mutated = deepcopy(chromosome)
    if len(mutated['deadweights']) == 0:
        return mutated

    dw_index = random.randrange(
        start=0,
        stop=len(mutated['deadweights']),
        step=1,
    )
    mutated['deadweights'].pop(dw_index)
    return mutated


def add_buoy(
    chromosome: Chromosome,
    min_position: int,
    max_position: int,
    min_distance_between_buoy_positions: int,
    min_distance_between_deadweight_positions: int,
    available_buoys: List[AvaliableBuoy],
    available_deadweights: List[AvaliableDeadweight],
    position_probabilities: List[ComponentPositionProbability],
) -> Chromosome:
    """Add a single random buoy"""
    mutated = deepcopy(chromosome)

    valid_positions = get_valid_positions(
        current_config=mutated,
        min_position=min_position,
        max_position=max_position,
        min_distance_between_buoy_positions=min_distance_between_buoy_positions,
        min_distance_between_deadweight_positions=min_distance_between_deadweight_positions,
    )

    if len(valid_positions) == 0:
        return mutated

    while True:
        if len(valid_positions) == 0:
            # We can't add a buoy, it does not respect the constraints
            return mutated

        position = _choose_random_position(
            valid_positions=valid_positions,
            position_probabilities=position_probabilities,
        )
        valid_positions.remove(position)

        avaliable_submerged_masses = [
            buoy['submerged_mass']
            for buoy in available_buoys
            if check_submerged_mass_per_position(
                position=position,
                current_config=mutated,
                new_mass=buoy['submerged_mass'],
                max_submerged_mass_per_position=buoy['max_per_position'],
            )
            and check_components_per_position(
                position=position,
                current_config=mutated,
                available_buoys=available_buoys,
                available_deadweights=available_deadweights,
            )
        ]

        if len(avaliable_submerged_masses) == 0:
            continue

        new_submerged_mass = _choose_random_submerged_mass(
            avaliable_submerged_masses=avaliable_submerged_masses,
        )
        mutated['buoys'].append(
            (
                position,
                new_submerged_mass,
            )
        )
        return mutated


def add_deadweight(
    chromosome: Chromosome,
    min_position: int,
    max_position: int,
    min_distance_between_buoy_positions: int,
    min_distance_between_deadweight_positions: int,
    available_buoys: List[AvaliableBuoy],
    available_deadweights: List[AvaliableDeadweight],
    position_probabilities: List[ComponentPositionProbability],
) -> Chromosome:
    """Add a single random deadweight"""

    mutated = deepcopy(chromosome)

    valid_positions = get_valid_positions(
        current_config=mutated,
        min_position=min_position,
        max_position=max_position,
        min_distance_between_buoy_positions=min_distance_between_buoy_positions,
        min_distance_between_deadweight_positions=min_distance_between_deadweight_positions,
    )

    if len(valid_positions) == 0:
        return mutated

    while True:
        if len(valid_positions) == 0:
            # We can't add a deadweight, it does not respect the constraints
            return mutated

        position = _choose_random_position(
            valid_positions=valid_positions,
            position_probabilities=position_probabilities,
        )
        valid_positions.remove(position)

        can_add_to_position = check_components_per_position(
            position=position,
            current_config=mutated,
            available_buoys=available_buoys,
            available_deadweights=available_deadweights,
        )
        if can_add_to_position is False:
            continue

        avaliable_masses = [
            dw['mass']
            for dw in available_deadweights
            if check_mass_per_position(
                position=position,
                current_config=mutated,
                new_mass=dw['mass'],
                max_mass_per_position=dw['max_per_position'],
            )
        ]

        if len(avaliable_masses) == 0:
            continue

        new_mass = _choose_random_mass(
            avaliable_masses=avaliable_masses,
        )
        mutated['deadweights'].append((position, new_mass))
        return mutated


def _choose_random_position(
    valid_positions: List[int],
    position_probabilities: List[ComponentPositionProbability],
) -> int:
    """Select a position based on provided probability distribution"""
    # Normalize probabilities if they don't sum to 1

    positions = [
        p['position']
        for p in position_probabilities
        if p['position'] in valid_positions
    ]
    probabilities = [
        p['probability']
        for p in position_probabilities
        if p['position'] in valid_positions
    ]

    # Sort to make sure probabilities have the same order as positions
    return random.choices(
        population=sorted(positions),
        weights=sorted(probabilities),
        k=1,
    )[0]


def _choose_random_mass(
    avaliable_masses: List[Number],
) -> Number:
    return random.choice(avaliable_masses)


def _choose_random_submerged_mass(
    avaliable_submerged_masses: List[Number],
) -> Number:
    for submerged_mass in avaliable_submerged_masses:
        # If there's an avaliable submerged mass between 50 and 250, make it
        # 2 times more likely to be chosen for UEH lines
        if 50 <= submerged_mass <= 250:
            return random.choices(
                population=avaliable_submerged_masses,
                weights=[
                    2 if m == submerged_mass else 1
                    for m in avaliable_submerged_masses
                ],
                k=1,
            )[0]

    # choose a random submerged mass
    return random.choice(avaliable_submerged_masses)


def _generate_double_grab_position(position: int) -> Tuple[int, int]:
    """Generate a double grab buoy position"""
    return (position, position + 3)
