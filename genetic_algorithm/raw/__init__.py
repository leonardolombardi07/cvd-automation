# External imports
import concurrent.futures as cf
import os
from typing import List, Tuple, Dict

# Internal imports
from DVCModel import DVCModel, Inputs


Individual = DVCModel
Population = List[Individual]
Fitness = float


def genetic_algorithm(
    inputs: Inputs,
    population_size: int,
    num_of_generations: int,
):
    population = _create_initial_population(
        size=population_size,
        inputs=inputs,
    )

    all_populations: List[Population] = []

    for _ in range(num_of_generations):
        all_populations.append(population[:])

        # Evaluate fitness in parallel
        fitnesses: List[Fitness] = []
        with cf.ThreadPoolExecutor(
            max_workers=os.cpu_count(),
        ) as executor:
            futures_to_fitness: Dict[
                cf.Future[Fitness],
                Individual,
            ] = {
                executor.submit(
                    fn=_fitness_function,
                    individual=individual
                ): individual
                for individual in population
            }

            for future in cf.as_completed(futures_to_fitness):
                # Assumming that the fitness function is not going to raise an exception
                fitnesses.append(future.result())

        population = _selection(
            population=population,
            fitnesses=fitnesses,
        )

        next_population: Population = []
        for i in range(0, len(population), 2):
            child1, child2 = _crossover(
                parent1=population[i],
                parent2=population[i + 1],
            )

            mutated_children = [
                _mutation(
                    individual=child,
                )
                for child in [child1, child2]
            ]

            next_population.append(*mutated_children)

        next_population = [
            max(population, key=_fitness_function),  # best individual
            *next_population,
        ]
        population = next_population


def _create_initial_population(size: int, inputs: Inputs) -> Population:
    population: Population = []

    for _ in range(size):
        individual = DVCModel(
            inputs=inputs,
        )
        individual.SetConfiguration({
            # TODO
            'buoys': [],
            'deadweights': [],
        })
        population.append(individual)

    return population


WEIGHTS = {
    'line_curvature': 1.0,
    'bending_restrictor_max_bending_moment': 1.0,
    'bending_restrictor_max_shear_force': 1.0,
    'vcm_bending_moment': 1.0,
    'vcm_shear_force': 1.0,
    'vcm_tension_force': 1.0,
}

FAILED_VERTICALIZATION_PENALTY = 10
UNEXPECTED_ERROR_PENALTY = 10


def _fitness_function(individual: DVCModel) -> Fitness:
    # TODO: implement a more complex fitness function

    # 0 sum means that the individual is valid
    # very high sum means that the individual is invalid
    fitness_sum = 0

    def _get_fitness():
        return 1/fitness_sum

    def _calculate_to_sum(
        weight: float,
        value: float,
        limit: float
    ):
        percentage_of_limit = abs(value / limit)
        return weight * percentage_of_limit

    try:
        vert_result = individual.Verticalize()
        # static_results = individual.GetResults()
        if vert_result['status'] != 'success':
            fitness_sum += FAILED_VERTICALIZATION_PENALTY
            return _get_fitness()

        individual.RunDynamicHeaveUp()

        dynamic_results = individual.GetResults()
        validations = individual.ValidateResults(results=dynamic_results)

        # Line
        line_mbr_val = validations['line_minimum_bending_radius']
        if line_mbr_val is not None:
            # Use curvature to be able to compare with the limit
            curvature = 1 / line_mbr_val['value']
            max_curvature = 1 / line_mbr_val['lower_limit']  # type: ignore
            fitness_sum += _calculate_to_sum(
                weight=WEIGHTS['line_curvature'],
                value=curvature,
                limit=max_curvature,  # type: ignore
            )

        # Bending restrictor
        br_val = validations['bending_restrictor']
        if br_val is not None:
            br_bm_val = br_val['bending_moment']
            fitness_sum += _calculate_to_sum(
                weight=WEIGHTS['bending_restrictor_max_bending_moment'],
                value=br_bm_val['value'],
                limit=br_bm_val['upper_limit'],  # type: ignore
            )

            br_sf_val = br_val['shear_force']
            if br_sf_val is not None:
                fitness_sum += _calculate_to_sum(
                    weight=WEIGHTS['bending_restrictor_max_shear_force'],
                    value=br_sf_val['value'],
                    limit=br_sf_val['upper_limit'],  # type: ignore
                )

        # VCM
        vcm_envelope_val = validations['vcm_envelope']
        if vcm_envelope_val is not None:
            vcm_bm_val = vcm_envelope_val['bending_moment']
            fitness_sum += _calculate_to_sum(
                weight=WEIGHTS['vcm_bending_moment'],
                value=vcm_bm_val['value'],
                limit=vcm_bm_val['upper_limit'],  # type: ignore
            )

            vcm_sf_val = vcm_envelope_val['shear_force']
            fitness_sum += _calculate_to_sum(
                weight=WEIGHTS['vcm_shear_force'],
                value=vcm_sf_val['value'],
                limit=vcm_sf_val['upper_limit'],  # type: ignore
            )

            vcm_tf_val = vcm_envelope_val['tension_force']
            fitness_sum += _calculate_to_sum(
                weight=WEIGHTS['vcm_tension_force'],
                value=vcm_tf_val['value'],
                limit=vcm_tf_val['upper_limit'],  # type: ignore
            )

        return _get_fitness()

    except Exception:
        return UNEXPECTED_ERROR_PENALTY


def _selection(
    population: Population,
    fitnesses: List[Fitness],
    tournament_size: int = 3
) -> Population:
    # TODO: implement a more complex _selection function
    return population


def _crossover(
    parent1: Individual,
    parent2: Individual,
) -> Tuple[Individual, Individual]:
    # TODO: implement a more complex _crossover function
    return parent1, parent2


def _mutation(
    individual: Individual,
) -> Individual:
    # TODO: implement a more complex _mutation function
    individual.SetConfiguration({
        'buoys': [],
        'deadweights': []
    }
    )
    return individual
