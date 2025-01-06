# External imports
from typing import List
import random

# Internal imports
from ..shared_types import (
    Parents,
    FitnessPopulation,
    Fitness,
)


def parent_selection(
    fitness_population: FitnessPopulation,
    num_of_parents: int,
) -> Parents:
    return tournament_selection(
        fitness_population=fitness_population,
        num_of_parents=num_of_parents,
        tournament_size=3,
    )
    return nsga_ii_selection(
        fitness_population=fitness_population,
        num_of_parents=num_of_parents,
    )


def tournament_selection(
    fitness_population: FitnessPopulation,
    num_of_parents: int,
    tournament_size: int,
) -> Parents:
    # Select parents using tournament selection
    selected_population: Parents = []

    while len(selected_population) < num_of_parents:
        tournament_population = random.sample(
            population=fitness_population,
            k=tournament_size,
        )

        # Select the best individual from the tournament
        best_individual = max(
            tournament_population,
            key=lambda x: x['fitness'][1],  # results fitness
        )

        selected_population.append(best_individual['chromosome'])

    return selected_population


def nsga_ii_selection(
    fitness_population: FitnessPopulation,
    num_of_parents: int,
) -> Parents:
    """
    NSGA-II selection operator.
    Returns selected parents based on non-dominated sorting and crowding distance.
    """

    # Calculate domination count and dominated solutions for each individual
    domination_count: List[int] = [0] * len(fitness_population)
    dominated_solutions: List[List[int]] = [
        [] for _ in range(len(fitness_population))
    ]

    # Calculate non-dominated fronts
    fronts: List[List[int]] = [[]]  # First front

    for i in range(len(fitness_population)):
        for j in range(i + 1, len(fitness_population)):
            if pareto_dominates(
                fitness_population[i]['fitness'],
                fitness_population[j]['fitness'],
            ):
                dominated_solutions[i].append(j)
                domination_count[j] += 1

            elif pareto_dominates(
                fitness_population[j]['fitness'],
                fitness_population[i]['fitness'],
            ):
                dominated_solutions[j].append(i)
                domination_count[i] += 1

        if domination_count[i] == 0:
            fronts[0].append(i)

    # Generate all fronts
    current_front = 0
    while fronts[current_front]:
        next_front: List[int] = []
        for i in fronts[current_front]:
            for j in dominated_solutions[i]:
                domination_count[j] -= 1
                if domination_count[j] == 0:
                    next_front.append(j)
        current_front += 1
        fronts.append(next_front)

    # Select parents based on fronts and crowding distance
    selected_population: Parents = []
    front_index = 0

    while len(selected_population) < num_of_parents and front_index < len(
        fronts
    ):
        current_front_indices = fronts[front_index]
        if not current_front_indices:
            front_index += 1
            continue

        # Calculate crowding distance for current front
        current_front_population = [
            fitness_population[i] for i in current_front_indices
        ]
        crowding_distances = calculate_crowding_distance(
            current_front_population
        )

        # Sort front by crowding distance
        front_with_distances = list(
            zip(current_front_indices, crowding_distances)
        )
        sorted_front = sorted(
            front_with_distances,
            key=lambda x: x[1],
            reverse=True,
        )

        # Add solutions from current front
        for idx, _ in sorted_front:
            if len(selected_population) < num_of_parents:
                selected_population.append(
                    fitness_population[idx]['chromosome']
                )
            else:
                break

        front_index += 1

    return selected_population


def pareto_dominates(fitness_a: Fitness, fitness_b: Fitness) -> bool:
    """
    Check if fitness_a dominates fitness_b in the Pareto sense.
    Returns True if fitness_a dominates fitness_b, False otherwise.
    """
    config_fitness_a, results_fitness_a = fitness_a
    config_fitness_b, results_fitness_b = fitness_b

    at_least_one_better = False

    # Check configuration fitness (assuming lower is better)
    if config_fitness_a > config_fitness_b:
        return False

    elif config_fitness_a < config_fitness_b:
        at_least_one_better = True

    # Check results fitness (assuming higher is better)
    if results_fitness_a < results_fitness_b:
        return False

    elif results_fitness_a > results_fitness_b:
        at_least_one_better = True

    return at_least_one_better


def calculate_crowding_distance(
    fitness_population: FitnessPopulation,
) -> List[float]:
    """
    Calculate crowding distance for each individual in the population.
    Used in NSGA-II selection.
    """
    num_of_parents = len(fitness_population)
    crowding_distances = [0.0] * num_of_parents

    if num_of_parents <= 2:
        raise ValueError(
            'Population size must be greater than 2 for crowding distance'
        )

    num_objectives = len(fitness_population[0]['fitness'])

    # For each objective
    for obj_index in range(num_objectives):
        # Sort by the objective
        sorted_pop = sorted(
            enumerate(fitness_population),
            key=lambda x: x[1]['fitness'][obj_index],
        )

        # Set boundary points to infinity
        orig_idx_first = sorted_pop[0][0]
        orig_idx_last = sorted_pop[-1][0]
        crowding_distances[orig_idx_first] = float('inf')
        crowding_distances[orig_idx_last] = float('inf')

        # Normalize objective values
        obj_range = (
            sorted_pop[-1][1]['fitness'][obj_index]
            - sorted_pop[0][1]['fitness'][obj_index]
        )

        if obj_range == 0:
            continue

        # Calculate crowding distance for intermediate points
        for i in range(1, num_of_parents - 1):
            orig_idx = sorted_pop[i][0]
            if crowding_distances[orig_idx] != float('inf'):
                prev_obj = sorted_pop[i - 1][1]['fitness'][obj_index]
                next_obj = sorted_pop[i + 1][1]['fitness'][obj_index]
                crowding_distances[orig_idx] += (
                    next_obj - prev_obj
                ) / obj_range

    return crowding_distances
