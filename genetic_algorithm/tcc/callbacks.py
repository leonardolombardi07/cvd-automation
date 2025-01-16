# External imports
from typing import List

from .shared_types import (
    Generation,
    Population,
    FitnessPopulation,
    Individual,
    Parents,
    Offspring,
    StopCriteriaEvaluation,
)
from .utils.logger import get_genetic_algorithm_logger
from .utils.log_utils import human_readable_population


ga_logger = get_genetic_algorithm_logger()


def on_start(
    initial_population: Population,
):
    ga_logger.info('Starting genetic algorithm.')
    ga_logger.info('\n\n\n\n')


def on_generation_start(
    generations: List[Generation],
    population: Population,
    generation_number: int,
):
    ga_logger.info(f'Generation {generation_number} started.')

    ga_logger.info('Population:')
    ga_logger.info(human_readable_population(population))

    ga_logger.info('\n')


def on_fitness(
    generations: List[Generation],
    population: Population,
    fitness_population: FitnessPopulation,
):
    ga_logger.info('Fitness evaluated.')

    ga_logger.info('Fitnesses')
    ga_logger.info(
        '\n'.join(
            f'{individual["fitness"]}' for individual in fitness_population
        )
    )

    ga_logger.info('\n')


def on_stop_criteria_evaluation(
    generations: List[Generation],
    fitness_population: FitnessPopulation,
    stop_evaluation: StopCriteriaEvaluation,
):
    ga_logger.info('Stop criteria evaluated.')
    ga_logger.info(stop_evaluation)


def on_parents(
    generations: List[Generation],
    population: Population,
    fitness_population: FitnessPopulation,
    elite_individuals: List[Individual],
    parents: Parents,
):
    ga_logger.info('Parents selected.')

    ga_logger.info('Parents:')
    ga_logger.info(human_readable_population(parents))

    ga_logger.info('\n')


def on_crossover(
    generations: List[Generation],
    population: Population,
    fitness_population: FitnessPopulation,
    elite_individuals: List[Individual],
    parents: Parents,
    offspring: Offspring,
):
    ga_logger.info('Crossover performed.')

    ga_logger.info('Offspring:')
    ga_logger.info(human_readable_population(offspring))

    ga_logger.info('\n')


def on_mutation(
    generations: List[Generation],
    population: Population,
    fitness_population: FitnessPopulation,
    elite_individuals: List[Individual],
    parents: Parents,
    offspring: Offspring,
    mutated_offspring: Offspring,
):
    ga_logger.info('Mutation performed.')

    ga_logger.info('Mutated offspring:')
    ga_logger.info(human_readable_population(mutated_offspring))

    ga_logger.info('\n')


def on_next_population(
    generations: List[Generation],
    population: Population,
    fitness_population: FitnessPopulation,
    elite_individuals: List[Individual],
    parents: Parents,
    offspring: Offspring,
    mutated_offspring: Offspring,
    next_population: Population,
):
    ga_logger.info('Next population selected.')

    ga_logger.info('Next population:')
    ga_logger.info(human_readable_population(next_population))

    ga_logger.info('\n')


def on_generation_end(
    generations: List[Generation],
    generation: Generation,
):
    ga_logger.info('Generation ended.')
    ga_logger.info('\n\n\n\n')


def on_end(
    generations: List[Generation],
):
    ga_logger.info('Genetic algorithm ended.')
