# Internal imports
from .shared_types import (
    ControlParameters,
)

MAX_BUOY_POSITION = 15
MAX_DEADWEIGHT_POSITION = 6


DEFAULT_CONTROL_PARAMETERS: ControlParameters = {
    'individuals_per_population': 9,
    'num_of_elite_individuals_to_preserve': 3,
    'num_of_parents_to_select': 6,
    'crossover_probability': 0.2,
    'mutation_probability': 0.5,
}
