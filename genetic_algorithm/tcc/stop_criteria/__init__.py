# External imports
from typing import List

# Internal imports
from ..shared_types import (
    Generation,
    FitnessPopulation,
    StopCriteria,
    StopCriteriaEvaluation,
)


def evaluate_stop_criteria(
    previous_generations: List[Generation],
    generation_number: int,
    fitness_population: FitnessPopulation,
    criteria: StopCriteria,
) -> StopCriteriaEvaluation:
    if generation_number >= criteria['max_generations']:
        return {
            'should_stop': True,
            'reason': 'reached_max_generations',
        }

    best_fitness = max(
        [fitness['fitness'] for fitness in fitness_population],
        key=lambda fitness: fitness[1],
    )

    if (
        criteria['fitness_threshold'] is not None
        and best_fitness[1] >= criteria['fitness_threshold']
    ):
        return {
            'should_stop': True,
            'reason': 'reached_fitness_threshold',
        }

    return {
        'should_stop': False,
        'reason': None,
    }
