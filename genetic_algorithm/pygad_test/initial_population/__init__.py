# External imports
from typing import List

# Internal imports
from DVCModel import Configuration
from ..shared_types import Individual
from .data import UEH_CONFIGURATIONS
from ..utils import get_configuration_as_individual


INDIVIDUALS_PER_POP = 9


def create_initial_population(
    recommended_configurations: List[Configuration],
) -> List[Individual]:
    population: List[Individual] = []

    # Make sure the configurations are limited by the number of individuals
    # Recommend configurations have priority
    # Then priority of UEH_CONFIGURATIONS is based on the order of the list

    num_of_recommended_configurations = len(recommended_configurations)

    truncated_configurations = [
        *recommended_configurations,
        *UEH_CONFIGURATIONS[
            0 : INDIVIDUALS_PER_POP - num_of_recommended_configurations
        ],
    ]

    for configuration in truncated_configurations:
        individual = get_configuration_as_individual(
            configuration=configuration,
        )
        population.append(individual)

    return population
