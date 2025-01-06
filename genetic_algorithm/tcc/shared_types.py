# External imports
from typing import (
    Tuple,
    Union,
    List,
    TypedDict,
)

# Internal imports
from DVCModel import (
    Configuration,
    ConfigurationBuoy,
    ConfigurationDeadweight,
)


Number = Union[int, float]

Gene = Union[
    ConfigurationBuoy,
    ConfigurationDeadweight,
]

Chromosome = Configuration
Individual = Chromosome
Population = List[Chromosome]
Offspring = List[Chromosome]
Parents = List[Chromosome]
Fitness = Tuple[
    Number,  # Configuration fitness
    Number,  # Results fitness
]


class FitnessIndividual(TypedDict):
    chromosome: Chromosome
    fitness: Fitness


FitnessPopulation = List[FitnessIndividual]


class Generation(TypedDict):
    population: Population
    fitnesses: List[Fitness]
    elite_individuals: List[Individual]
    parents: Parents
    offspring: Offspring
    mutated_offspring: Offspring
    next_population: Population
