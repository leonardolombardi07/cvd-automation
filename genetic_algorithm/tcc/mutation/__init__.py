# External imports
from typing import List, Set, TypedDict, Literal, Dict
import random
from copy import deepcopy

# Internal imports
from ..shared_types import (
    Population,
    Offspring,
    Chromosome,
    Number,
)
from DVCModel import (
    AvaliableBuoy,
    AvaliableDeadweight,
)
from .operations import (
    change_buoy_position,
    change_deadweight_position,
    change_buoy_submerged_mass,
    change_deadweight_mass,
    remove_buoy,
    remove_deadweight,
    add_buoy,
    add_deadweight,
)
from .utils import (
    get_buoy_position_probabilities,
    get_deadweight_position_probabilities,
)


class MutationConfig(TypedDict):
    """Configuration parameters for mutation operations"""

    available_buoys: List[AvaliableBuoy]
    min_buoy_position: int
    max_buoy_position: int
    min_distance_between_buoy_positions: int
    max_submerged_mass_per_position: Number

    available_deadweights: List[AvaliableDeadweight]
    min_deadweight_position: int
    max_deadweight_position: int
    min_distance_between_deadweight_positions: int
    max_mass_per_position: Number


OperationName = Literal[
    'change_buoy_position',
    'change_deadweight_position',
    'change_buoy_submerged_mass',
    'change_deadweight_mass',
    'remove_buoy',
    'remove_deadweight',
    'add_buoy',
    'add_deadweight',
]


def mutation(
    offspring: Offspring,
    mutation_config: MutationConfig,
    mutation_probability: float,
    previous_populations: List[Population],
) -> Offspring:
    """
    Main mutation function that applies mutation operators to a population.

    This function takes a population of chromosomes and applies mutation operators
    based on provided probabilities and configuration. For each individual:
    1. Decides whether to apply mutation based on mutation_probability
    2. If mutating, selects exactly one mutation operator based on relative probabilities
    3. If the resulting chromosome is a duplicate, tries additional mutations

    Args:
        offspring: Population to mutate
        mutation_config: Configuration containing all mutation parameters
        mutation_probability: Overall probability of applying mutation
        probabilities: Relative probabilities for different mutation operators
        previous_populations: List of previous populations to avoid duplicates

    Returns:
        New population with mutated individuals
    """
    mutated_offspring: Offspring = []

    seen_configurations: Set[str] = set()
    last_population = previous_populations[-1] if previous_populations else []
    for prev_pop in [last_population]:
        for individual in prev_pop:
            seen_configurations.add(str(individual))

    def _apply_mutation(chromosome: Chromosome) -> Chromosome:
        if (
            len(chromosome['buoys']) == 0
            and len(chromosome['deadweights']) == 0
        ):
            # Only consider add_buoy and add_deadweight operations
            probabilities: Dict[OperationName, float] = {
                'add_buoy': 0.8,
                'add_deadweight': 0.2,
            }

        if len(chromosome['deadweights']) > 0 and len(chromosome['buoys']) == 0:
            # Consider all operations, except change_buoy_position, change_buoy_submerged_mass, and remove_buoy
            probabilities = {
                'change_deadweight_mass': 0.1,
                'change_deadweight_position': 0.5,
                'remove_deadweight': 0.1,
                'add_buoy': 0.05,
                'add_deadweight': 0.25,
            }

            if len(chromosome['deadweights']) > 4:
                probabilities['remove_deadweight'] = 0.3
                probabilities['add_deadweight'] = 0.05

        elif (
            len(chromosome['buoys']) > 0 and len(chromosome['deadweights']) == 0
        ):
            # Consider all operations, except change_deadweight_position, change_deadweight_mass, and remove_deadweight
            probabilities = {
                'change_buoy_submerged_mass': 0.1,
                'change_buoy_position': 0.55,
                'remove_buoy': 0.05,
                'add_buoy': 0.25,
                'add_deadweight': 0.05,
            }
            if len(chromosome['buoys']) > 5:
                probabilities['remove_buoy'] = 0.3
                probabilities['add_buoy'] = 0.05

        else:  # Both buoys and deadweights are present
            probabilities = {
                'change_buoy_position': 0.05,
                'change_buoy_submerged_mass': 0.05,
                'change_deadweight_position': 0.05,
                'change_deadweight_mass': 0.05,
                'remove_buoy': 0.2,
                'remove_deadweight': 0.4,
                'add_buoy': 0.1,
                'add_deadweight': 0.1,
            }
            if len(chromosome['buoys']) > 5:
                probabilities['remove_buoy'] = 0.3
                probabilities['add_buoy'] = 0.05

            if len(chromosome['deadweights']) > 4:
                probabilities['remove_deadweight'] = 0.3
                probabilities['add_deadweight'] = 0.05

        operation = random.choices(
            population=list(probabilities.keys()),
            weights=list(probabilities.values()),
        )[0]

        # Make sure the original chromosome is not modified
        chromosome = deepcopy(chromosome)

        buoy_position_probabilities = get_buoy_position_probabilities(
            min_position=mutation_config['min_buoy_position'],
            max_position=mutation_config['max_buoy_position'],
        )

        deadweight_position_probabilities = (
            get_deadweight_position_probabilities(
                min_position=mutation_config['min_deadweight_position'],
                max_position=mutation_config['max_deadweight_position'],
            )
        )

        if operation == 'change_buoy_position':
            mutated = change_buoy_position(
                chromosome=chromosome,
                min_position=mutation_config['min_buoy_position'],
                max_position=mutation_config['max_buoy_position'],
                min_distance_between_buoy_positions=mutation_config[
                    'min_distance_between_buoy_positions'
                ],
                min_distance_between_deadweight_positions=mutation_config[
                    'min_distance_between_deadweight_positions'
                ],
                position_probabilities=buoy_position_probabilities,
                double_grab_probability=0.1,
            )

        elif operation == 'change_deadweight_position':
            mutated = change_deadweight_position(
                chromosome=chromosome,
                min_position=mutation_config['min_deadweight_position'],
                max_position=mutation_config['max_deadweight_position'],
                min_distance_between_buoy_positions=mutation_config[
                    'min_distance_between_buoy_positions'
                ],
                min_distance_between_deadweight_positions=mutation_config[
                    'min_distance_between_deadweight_positions'
                ],
                position_probabilities=deadweight_position_probabilities,
            )

        elif operation == 'change_buoy_submerged_mass':
            mutated = change_buoy_submerged_mass(
                chromosome=chromosome,
                available_buoys=mutation_config['available_buoys'],
                available_deadweights=mutation_config['available_deadweights'],
                max_submerged_mass_per_position=mutation_config[
                    'max_submerged_mass_per_position'
                ],
            )

        elif operation == 'change_deadweight_mass':
            mutated = change_deadweight_mass(
                chromosome=chromosome,
                available_buoys=mutation_config['available_buoys'],
                available_deadweights=mutation_config['available_deadweights'],
                max_mass_per_position=mutation_config['max_mass_per_position'],
            )

        elif operation == 'remove_buoy':
            mutated = remove_buoy(chromosome=chromosome)

        elif operation == 'remove_deadweight':
            mutated = remove_deadweight(chromosome=chromosome)

        elif operation == 'add_buoy':
            mutated = add_buoy(
                chromosome=chromosome,
                min_position=mutation_config['min_buoy_position'],
                max_position=mutation_config['max_buoy_position'],
                min_distance_between_buoy_positions=mutation_config[
                    'min_distance_between_buoy_positions'
                ],
                min_distance_between_deadweight_positions=mutation_config[
                    'min_distance_between_deadweight_positions'
                ],
                position_probabilities=buoy_position_probabilities,
                available_buoys=mutation_config['available_buoys'],
                available_deadweights=mutation_config['available_deadweights'],
            )

        elif operation == 'add_deadweight':
            mutated = add_deadweight(
                chromosome=chromosome,
                min_position=mutation_config['min_deadweight_position'],
                max_position=mutation_config['max_deadweight_position'],
                min_distance_between_buoy_positions=mutation_config[
                    'min_distance_between_buoy_positions'
                ],
                min_distance_between_deadweight_positions=mutation_config[
                    'min_distance_between_deadweight_positions'
                ],
                position_probabilities=deadweight_position_probabilities,
                available_buoys=mutation_config['available_buoys'],
                available_deadweights=mutation_config['available_deadweights'],
            )

        else:
            raise ValueError(f'Invalid operation: {operation}')

        if str(mutated) not in seen_configurations:
            return mutated

        else:
            # TODO: implement max retries to avoid infinite loops / recursive errors
            # Apply better strategy to avoid duplicates
            return _apply_mutation(chromosome)

    for chromosome in offspring:
        if random.random() > mutation_probability:
            mutated = chromosome

        else:
            mutated = _apply_mutation(chromosome)

        mutated_offspring.append(mutated)
        seen_configurations.add(str(mutated))

    return mutated_offspring
