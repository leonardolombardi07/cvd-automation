# External imports
from pygad import GA
from typing import List, Union, Literal, cast

# Internal imports
from .shared_types import Population, Offspring, Fitness
from .utils import get_individual_as_configuration


def on_start(ga: GA):
    print("on_start()")

    individuals = cast(
        Population,
        ga.population  # type: ignore
    )
    for i, individual in enumerate(individuals):
        individual_number = i+1
        config = get_individual_as_configuration(individual)
        print(f"Individual {individual_number}: {config}")


def on_fitness(ga: GA, population_fitness: List[Fitness]):
    print("on_fitness()")


def on_parents(ga: GA, selected_parents: Population):
    print("on_parents()")


def on_crossover(ga: GA, offspring_crossover: Offspring):
    print("on_crossover()")


def on_mutation(ga: GA, offspring_mutation: Offspring):
    print("on_mutation()")

    individuals = cast(
        Population,
        ga.population  # type: ignore
    )
    for i, individual in enumerate(individuals):
        individual_number = i+1
        config = get_individual_as_configuration(individual)
        print(f"Individual {individual_number}: {config}")


def on_generation(ga: GA) -> Union[
    Literal['stop'],
    None
]:
    # https://pygad.readthedocs.io/en/latest/pygad_more.html#stop-at-any-generation
    print("on_generation()")

    best_solution = ga.best_solution()  # type: ignore
    best_fitness = cast(
        Fitness,
        best_solution[1]
    )
    best_results_fitness = best_fitness[1]
    if best_results_fitness > 0:
        # Model is valid, stop
        return 'stop'


def on_stop(ga: GA, last_population_fitness: List[Fitness]):
    print("on_stop()")
