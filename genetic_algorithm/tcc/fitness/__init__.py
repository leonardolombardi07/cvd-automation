# External imports
import concurrent.futures as cf
import tempfile
import os
from typing import List
from random import randint

# Internal imports
from DVCModel import DVCModel
from .calculate_config_fitness import calculate_config_fitness
from .calculate_results_fitness import calculate_results_fitness
from ..shared_types import Population, Fitness, Number, Individual
from ..utils.logger import get_model_logger


model_logger = get_model_logger()


def fitness(
    dvc_model: DVCModel,
    population: Population,
    generation_number: int,
    is_testing: bool = False,
) -> List[Fitness]:
    if is_testing:
        return _get_testing_fitness(population=population)

    model_paths: List[str] = []
    config_fitnesses: List[Number] = []
    for i, individual in enumerate(population):
        individual_number = i + 1

        config_fitnesses.append(calculate_config_fitness(individual))
        dvc_model.SetConfiguration(individual)

        model_path = os.path.join(
            tempfile.gettempdir(),
            f'individual_{individual_number}.yml',
        )
        dvc_model.SaveData(path=model_path)

        model_paths.append(model_path)

    results_fitnesses: List[Number] = []
    with cf.ProcessPoolExecutor() as executor:
        futures_to_fitness = {
            executor.submit(
                fn=_calculate_results_fitness_with_logging,
                model_path=model_path,
                generation_number=generation_number,
            ): model_path
            for model_path in model_paths
        }

        for future in cf.as_completed(futures_to_fitness):
            fitness = future.result()
            results_fitnesses.append(fitness)

    return [
        (config_fitness, results_fitness)
        for config_fitness, results_fitness in zip(
            config_fitnesses, results_fitnesses
        )
    ]


def _calculate_results_fitness_with_logging(
    model_path: str,
    generation_number: int,
) -> Number:
    model_name = os.path.basename(model_path)

    cleanup_logging = model_logger.start_logging(
        filename=f'generation_{generation_number}\\{model_name}.log',
    )

    try:
        return calculate_results_fitness(model_path=model_path)

    finally:
        cleanup_logging()


def _get_testing_fitness(population: Population) -> List[Fitness]:
    fitnesses: List[Fitness] = []

    def _get_test_result_fitness(individual: Individual):
        if (
            len(individual['buoys']) == 0
            and len(individual['deadweights']) == 0
        ):
            return 1000

        else:
            return randint(-1000, 1000)

    for individual in population:
        fitnesses.append(
            (
                calculate_config_fitness(individual),
                _get_test_result_fitness(individual),
            )
        )

    return fitnesses
