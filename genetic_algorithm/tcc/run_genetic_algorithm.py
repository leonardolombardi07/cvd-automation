# External imports
from typing import List

# Internal imports
from DVCModel import DVCModel
from .initial_population import create_initial_population
from .fitness import fitness
from .elitism import get_elite_individuals
from .parent_selection import parent_selection
from .crossover import crossover
from .mutation import mutation
from .stop_criteria import evaluate_stop_criteria
from .constants import (
    MAX_BUOY_POSITION,
    MAX_DEADWEIGHT_POSITION,
    DEFAULT_CONTROL_PARAMETERS,
)
from .callbacks import (
    on_start,
    on_generation_start,
    on_fitness,
    on_stop_criteria_evaluation,
    on_parents,
    on_crossover,
    on_mutation,
    on_next_population,
    on_generation_end,
    on_end,
)
from .shared_types import (
    ControlParameters,
    UserParameters,
    Population,
    FitnessPopulation,
    Generation,
)


def run_genetic_algorithm(
    user_parameters: UserParameters,
    control_parameters: ControlParameters = DEFAULT_CONTROL_PARAMETERS,
):
    initial_population: Population = create_initial_population(
        recommended_configurations=user_parameters[
            'recommended_configurations'
        ],
        individuals_per_population=control_parameters[
            'individuals_per_population'
        ],
    )

    populations: List[Population] = [
        initial_population,
    ]

    on_start(
        initial_population=populations[0],
    )

    dvc_model = DVCModel(
        inputs=user_parameters['analysis_inputs'],
    )

    generations: List[Generation] = []

    for generation_number in range(
        1,
        user_parameters['max_number_of_generations'],
    ):
        population = populations[-1]

        on_generation_start(
            generations=generations,
            population=population,
            generation_number=generation_number,
        )

        fitnesses = fitness(
            dvc_model=dvc_model,
            population=population,
            generation_number=generation_number,
            is_testing=False,
        )

        fitness_population: FitnessPopulation = [
            {'chromosome': chromosome, 'fitness': fitness}
            for chromosome, fitness in zip(population, fitnesses)
        ]
        on_fitness(
            generations=generations,
            population=population,
            fitness_population=fitness_population,
        )

        stop_evaluation = evaluate_stop_criteria(
            generation_number=generation_number,
            previous_generations=generations,
            fitness_population=fitness_population,
            criteria={
                'max_generations': user_parameters['max_number_of_generations'],
                'fitness_threshold': None,
            },
        )
        on_stop_criteria_evaluation(
            generations=generations,
            fitness_population=fitness_population,
            stop_evaluation=stop_evaluation,
        )
        if stop_evaluation['should_stop']:
            on_end(
                generations=generations,
            )
            break

        elite_individuals = get_elite_individuals(
            fitness_population=fitness_population,
            elitism=control_parameters['num_of_elite_individuals_to_preserve'],
        )

        parents = parent_selection(
            fitness_population=fitness_population,
            num_of_parents=control_parameters['num_of_parents_to_select'],
        )
        on_parents(
            generations=generations,
            population=population,
            fitness_population=fitness_population,
            elite_individuals=elite_individuals,
            parents=parents,
        )

        offspring = crossover(
            parents=parents,
            offspring_size=len(population) - len(elite_individuals),
            crossover_probability=control_parameters['crossover_probability'],
        )
        on_crossover(
            generations=generations,
            population=population,
            fitness_population=fitness_population,
            elite_individuals=elite_individuals,
            parents=parents,
            offspring=offspring,
        )

        analysis_inputs = user_parameters['analysis_inputs']
        mutated_offspring = mutation(
            offspring=offspring,
            previous_populations=populations,
            mutation_probability=control_parameters['mutation_probability'],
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
        on_mutation(
            generations=generations,
            population=population,
            fitness_population=fitness_population,
            elite_individuals=elite_individuals,
            parents=parents,
            offspring=offspring,
            mutated_offspring=mutated_offspring,
        )

        next_population = [
            *elite_individuals,
            *mutated_offspring,
        ]
        populations.append(next_population)
        on_next_population(
            generations=generations,
            population=population,
            fitness_population=fitness_population,
            elite_individuals=elite_individuals,
            parents=parents,
            offspring=offspring,
            mutated_offspring=mutated_offspring,
            next_population=next_population,
        )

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

        on_generation_end(
            generations=generations,
            generation=generations[-1],
        )
