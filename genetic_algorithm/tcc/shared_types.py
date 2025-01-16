# External imports
from typing import (
    Tuple,
    Union,
    List,
    TypedDict,
    Literal,
)

# Internal imports
from DVCModel import (
    Inputs,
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


class ControlParameters(TypedDict):
    individuals_per_population: int
    num_of_elite_individuals_to_preserve: int
    num_of_parents_to_select: int
    crossover_probability: float
    mutation_probability: float


class UserParameters(TypedDict):
    analysis_inputs: Inputs
    recommended_configurations: List[Configuration]
    max_number_of_generations: int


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


class StopCriteria(TypedDict):
    max_generations: int
    fitness_threshold: Union[float, None]


class ShouldStopStopCriteriaEvaluation(TypedDict):
    should_stop: Literal[True]
    reason: Literal[
        'reached_max_generations',
        'reached_max_time',
        'reached_fitness_threshold',
    ]


class ShouldNotStopStopCriteriaEvaluation(TypedDict):
    should_stop: Literal[False]
    reason: None


StopCriteriaEvaluation = Union[
    ShouldStopStopCriteriaEvaluation,
    ShouldNotStopStopCriteriaEvaluation,
]
