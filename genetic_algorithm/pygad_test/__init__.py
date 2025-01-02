# External imports
from pygad import GA
from typing import List
from typing_extensions import TypedDict, NotRequired

# Internal imports
from .initial_population import (
    create_initial_population,
    INDIVIDUALS_PER_POP,
)
from .fitness import get_fitness_function
from .parent_selection import (
    get_parent_selection_type,
    NUM_PARENTS_MATING,
)
from .crossover import get_crossover_type
from .mutation import get_mutation_type
from .callbacks import (
    on_start,
    on_fitness,
    on_parents,
    on_crossover,
    on_mutation,
    on_generation,
    on_stop,
)
from .constants import (
    NON_EXISTENT_POSITION,
    NON_EXISTENT_BUOY_SUBMERGED_MASS,
    NON_EXISTENT_DEADWEIGHT_MASS,
)
from DVCModel import (
    DVCModel,
    Inputs,
    AvaliableBuoy,
    AvaliableDeadweight,
    Configuration,
)
from .shared_types import (
    Number,
)


class GeneticAlgorithmUserInputs(TypedDict):
    recommended_configurations: NotRequired[
        List[Configuration]
    ]


def run_genetic_algorithm(
    model_inputs: Inputs,
):
    dvc_model = DVCModel(
        inputs=model_inputs,
    )

    ga = GA(  # type: ignore
        gene_space=_get_gene_space(
            avaliable_buoys=model_inputs['available_buoys'],
            avaliable_deadweights=model_inputs['available_deadweights'],
            min_position=model_inputs['validation_criteria']['min_distance_between_buoys_and_vcm_flange'],
            max_position=15,
        ),
        gene_type=[
            # Buoy 1
            int,
            int,

            # Buoy 2
            int,
            int,

            # Buoy 3
            int,
            int,

            # Deadweight 1
            int,
            [float, 3],

            # Deadweight 2
            int,
            [float, 3],
        ],
        num_generations=10,

        # Keep X individuals from previous generation on the next
        keep_elitism=3,


        initial_population=create_initial_population(
            recommended_configurations=[],
        ),

        # Adapted from the Docs:
        # "A new optional parameter called fitness_batch_size is supported to calculate
        # the fitness function in batches. If it is assigned the value 1 or None (default),
        # then the normal flow is used where the fitness function is called for each
        # individual solution. If the fitness_batch_size parameter is assigned a value
        # satisfying this condition 1 < fitness_batch_size <= individuals_per_pop,
        # then the solutions are grouped into batches of size fitness_batch_size
        # and the fitness function is called once for each batch.
        # Check the Batch Fitness Calculation section for more details and examples.
        # Added in from PyGAD 2.19.0."
        # See:
        # https://pygad.readthedocs.io/en/latest/pygad_more.html#batch-fitness-calculation
        # LLO: The idea is to make sure ALL the solutions are evaluated in parallel.
        # By using the fitness batch functionality, we can evaluate all the solutions
        # in the same function, which give us greater control over the parallelization.
        fitness_batch_size=INDIVIDUALS_PER_POP,
        fitness_func=get_fitness_function(
            dvc_model=dvc_model,
        ),

        parent_selection_type=get_parent_selection_type(),
        num_parents_mating=NUM_PARENTS_MATING,

        crossover_type=get_crossover_type(),

        mutation_type=get_mutation_type(),

        # Callbacks
        # See:
        # https://pygad.readthedocs.io/en/latest/pygad_more.html#use-functions-and-methods-to-build-fitness-and-callbacks
        on_start=on_start,
        on_fitness=on_fitness,
        on_parents=on_parents,
        on_crossover=on_crossover,
        on_mutation=on_mutation,
        on_generation=on_generation,
        on_stop=on_stop,

        # Make sure we can plot everything we need at the end
        # and we cache solutions
        save_best_solutions=True,
        save_solutions=True,
    )

    ga.run()  # type: ignore
    ga.plot_fitness(  # type: ignore
        label=['Configuration', 'Results']
    )
    ga.plot_genes(  # type: ignore
        graph_type='boxplot',
        solutions='all'
    )


def _get_gene_space(
    avaliable_buoys: List[AvaliableBuoy],
    avaliable_deadweights: List[AvaliableDeadweight],
    min_position: int,
    max_position: int,
) -> List[
    List[Number]
]:
    valid_positions: List[Number] = [
        NON_EXISTENT_POSITION,
        *range(min_position, max_position + 1),
    ]

    avaliable_submerged_masses: List[Number] = [
        NON_EXISTENT_BUOY_SUBMERGED_MASS,
        *[
            buoy['submerged_mass']
            for buoy in avaliable_buoys
        ]
    ]
    avaliable_deadweight_masses: List[Number] = [
        NON_EXISTENT_DEADWEIGHT_MASS,
        *[
            deadweight['mass']
            for deadweight in avaliable_deadweights
        ]
    ]

    return [
        # Buoy 1
        valid_positions,
        avaliable_submerged_masses,

        # Buoy 2
        valid_positions,
        avaliable_submerged_masses,

        # Buoy 3
        valid_positions,
        avaliable_submerged_masses,

        # Deadweight 1
        valid_positions,
        avaliable_deadweight_masses,

        # Deadweight 2
        valid_positions,
        avaliable_deadweight_masses,
    ]
