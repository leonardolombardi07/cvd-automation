# External imports
from typing import List

# Internal imports
from ..shared_types import (
    FitnessPopulation,
    Individual,
)


def get_elite_individuals(
    fitness_population: FitnessPopulation,
    elitism: int,
) -> List[Individual]:
    if elitism == 0:
        return []

    else:
        return [
            fit_individual['chromosome']
            for fit_individual in sorted(
                fitness_population,
                key=lambda x: x['fitness'],
                reverse=True,
            )[:elitism]
        ]
