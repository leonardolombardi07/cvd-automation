# External imports
from typing import List

# Internal imports
from DVCModel import DVCModel, Inputs, Configuration
from .initial_population import create_initial_population
from .fitness import calculate_fitness
from .parent_selection import parent_selection
from .crossover import crossover
from .mutation import mutation
from .constants import (
    INDIVIDUALS_PER_POPULATION,
    NUM_OF_PARENTS_TO_SELECT,
    CROSSOVER_PROBABILITY,
    MUTATION_PROBABILITY,
    MAX_BUOY_POSITION,
    MAX_DEADWEIGHT_POSITION,
    ELITISM,
)
from .shared_types import (
    Population,
    Individual,
    FitnessPopulation,
    Generation,
)


def run_genetic_algorithm(
    analysis_inputs: Inputs,
    num_of_generations: int,
    recommended_configurations: List[Configuration] = [],
):
    dvc_model = DVCModel(
        inputs=analysis_inputs,
    )

    populations: List[Population] = [
        create_initial_population(
            recommended_configurations=recommended_configurations,
            individuals_per_population=INDIVIDUALS_PER_POPULATION,
        )
    ]

    generations: List[Generation] = []

    for i in range(num_of_generations):
        generation_number = i + 1
        print(f'Generation {generation_number}...')

        population = populations[-1]

        fitnesses = calculate_fitness(
            dvc_model=dvc_model,
            population=population,
            is_testing=True,
        )

        fitness_population: FitnessPopulation = [
            {'chromosome': chromosome, 'fitness': fitness}
            for chromosome, fitness in zip(population, fitnesses)
        ]

        elite_individuals = _get_elite_individuals(
            fitness_population=fitness_population,
            elitism=ELITISM,
        )

        parents = parent_selection(
            fitness_population=fitness_population,
            num_of_parents=NUM_OF_PARENTS_TO_SELECT,
        )

        offspring = crossover(
            parents=parents,
            offspring_size=len(population) - len(elite_individuals),
            crossover_probability=CROSSOVER_PROBABILITY,
        )
        print('Offspring:')
        for off in offspring:
            print(off)

        mutated_offspring = mutation(
            offspring=offspring,
            previous_populations=populations,
            mutation_probability=MUTATION_PROBABILITY,
            mutation_config={
                # Buoys
                'available_buoys': analysis_inputs['available_buoys'],
                'min_buoy_position': analysis_inputs['validation_criteria'][
                    'min_distance_between_buoys_and_vcm_flange'
                ],
                'max_buoy_position': MAX_BUOY_POSITION,
                'min_distance_between_buoy_positions': analysis_inputs[
                    'validation_criteria'
                ]['min_distance_between_buoy_positions'],
                'max_submerged_mass_per_position': analysis_inputs[
                    'validation_criteria'
                ]['max_buoys_submerged_mass_per_position'],
                # Deadweights
                'available_deadweights': analysis_inputs[
                    'available_deadweights'
                ],
                'min_deadweight_position': analysis_inputs[
                    'validation_criteria'
                ]['min_distance_between_deadweights_and_vcm_flange'],
                'max_deadweight_position': MAX_DEADWEIGHT_POSITION,
                'min_distance_between_deadweight_positions': analysis_inputs[
                    'validation_criteria'
                ]['min_distance_between_deadweight_positions'],  # type: ignore
                'max_mass_per_position': analysis_inputs['validation_criteria'][
                    'max_deadweights_mass_per_position'
                ],
            },
        )
        print('Mutated offspring:')
        for off in mutated_offspring:
            print(off)

        next_population = [
            *elite_individuals,
            *mutated_offspring,
        ]
        populations.append(next_population)

        generations.append(
            {
                'population': population,
                'fitnesses': fitnesses,
                'elite_individuals': elite_individuals,
                'parents': parents,
                'offspring': offspring,
                'mutated_offspring': mutated_offspring,
                'next_population': next_population,
            }
        )
        print('\n \n')


def _get_elite_individuals(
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
