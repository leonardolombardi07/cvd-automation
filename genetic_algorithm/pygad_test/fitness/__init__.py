# External imports
from pygad import GA
import concurrent.futures as cf
import tempfile
import os
from typing import List
from random import randint

# Internal imports
from DVCModel import DVCModel
from .calculate_config_fitness import calculate_config_fitness
from .calculate_results_fitness import calculate_results_fitness
from ..shared_types import Individual, Fitness, Number
from ..utils import get_individual_as_configuration
from logger_test import ParallelLoggerManager


IS_TESTING = False


logger_manager = ParallelLoggerManager(
    log_files_dirpath='logs',
)


def get_fitness_function(
    dvc_model: DVCModel,
):
    def fitness_function(
        ga: GA,
        individuals: List[Individual],
        individual_indices: List[int],
    ) -> List[Fitness]:
        """
        LLO: I renamed "solutions" to "individuals" to be more clear.

        See:
        https://pygad.readthedocs.io/en/latest/pygad_more.html#batch-fitness-calculation
        to understand the parameters of this function.
        """
        if IS_TESTING:
            return _get_testing_fitness(individuals=individuals)

        model_paths: List[str] = []
        config_fitnesses: List[Number] = []
        for i, individual in enumerate(individuals):
            individual_number = i + 1

            config = get_individual_as_configuration(individual)
            dvc_model.SetConfiguration(config)
            config_fitnesses.append(calculate_config_fitness(config))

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
                ): model_path
                for model_path in model_paths
            }

            for future in cf.as_completed(futures_to_fitness):
                fitness = future.result()
                results_fitnesses.append(fitness)

        fitnesses: List[Fitness] = [
            (config_fitness, results_fitness)
            for config_fitness, results_fitness in zip(
                config_fitnesses, results_fitnesses
            )
        ]

        return fitnesses

    return fitness_function


def _calculate_results_fitness_with_logging(model_path: str) -> Number:
    model_name = os.path.basename(model_path)

    cleanup_logging = logger_manager.start_logging(
        filename=f'{model_name}.log',
    )

    try:
        return calculate_results_fitness(model_path=model_path)

    finally:
        cleanup_logging()


def _get_testing_fitness(individuals: List[Individual]) -> List[Fitness]:
    fitnesses: List[Fitness] = []

    for individual in individuals:
        config = get_individual_as_configuration(individual)
        fitnesses.append(
            (
                calculate_config_fitness(config),
                randint(-1000, -50),
            )
        )

    return fitnesses
