# crossover_operators.py
from typing import Tuple
import random
from copy import deepcopy

from ..shared_types import (
    Parents,
    Chromosome,
    Offspring,
)


def crossover(
    parents: Parents,
    offspring_size: int,
    crossover_probability: float,
) -> Offspring:
    """
    Applies selected crossover method to create a new population.

    Args:
        parents: List of parent chromosomes to be used for crossover
        offspring_size: Number of offspring to generate
        crossover_probability: Probability of crossover occurring for each pair

    Returns:
        List of offspring chromosomes
    """

    offspring: Offspring = []
    num_parents = len(parents)

    if num_parents < 2:
        raise ValueError('Need at least 2 parents for crossover')

    # Generate pairs until we have enough offspring
    while len(offspring) < offspring_size:
        # Randomly select two different parents
        parent_indices = random.sample(range(num_parents), 2)
        parent1 = parents[parent_indices[0]]
        parent2 = parents[parent_indices[1]]

        # Perform crossover to get two children
        child1, child2 = two_point_crossover(
            parent1=parent1,
            parent2=parent2,
            crossover_probability=crossover_probability,
        )

        # Add children, respecting offspring_size limit
        remaining = offspring_size - len(offspring)

        if remaining >= 2:
            offspring.extend([child1, child2])
        elif remaining == 1:
            # If we only need one more, randomly choose one child
            offspring.append(random.choice([child1, child2]))
        else:
            break

    return offspring


def two_point_crossover(
    parent1: Chromosome,
    parent2: Chromosome,
    crossover_probability: float,
) -> Tuple[Chromosome, Chromosome]:
    """
    Performs two-point crossover separately on buoys and deadweights.
    Swaps segments between two random points to create new offspring.
    """
    # If crossover does not happen, return clones of parents
    if random.random() > crossover_probability:
        return deepcopy(parent1), deepcopy(parent2)

    child1 = deepcopy(parent1)
    child2 = deepcopy(parent2)

    # Crossover on buoys
    if parent1['buoys'] and parent2['buoys']:
        len1 = len(parent1['buoys'])
        len2 = len(parent2['buoys'])

        if len1 > 1 and len2 > 1:
            point1 = sorted(random.sample(range(len1), 2))
            point2 = sorted(random.sample(range(len2), 2))

            # Perform crossover between points
            child1['buoys'] = (
                parent1['buoys'][: point1[0]]
                + parent2['buoys'][point2[0] : point2[1]]
                + parent1['buoys'][point1[1] :]
            )
            child2['buoys'] = (
                parent2['buoys'][: point2[0]]
                + parent1['buoys'][point1[0] : point1[1]]
                + parent2['buoys'][point2[1] :]
            )

    # Crossover on deadweights
    if parent1['deadweights'] and parent2['deadweights']:
        len1 = len(parent1['deadweights'])
        len2 = len(parent2['deadweights'])

        if len1 > 1 and len2 > 1:
            point1 = sorted(random.sample(range(len1), 2))
            point2 = sorted(random.sample(range(len2), 2))

            child1['deadweights'] = (
                parent1['deadweights'][: point1[0]]
                + parent2['deadweights'][point2[0] : point2[1]]
                + parent1['deadweights'][point1[1] :]
            )
            child2['deadweights'] = (
                parent2['deadweights'][: point2[0]]
                + parent1['deadweights'][point1[0] : point1[1]]
                + parent2['deadweights'][point2[1] :]
            )

    return child1, child2
