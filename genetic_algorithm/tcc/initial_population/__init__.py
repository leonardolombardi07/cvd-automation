# External imports
from typing import List

# Internal imports
from DVCModel import Configuration
from ..shared_types import Population
from .data import UEH_CONFIGURATIONS


def create_initial_population(
    recommended_configurations: List[Configuration],
    individuals_per_population: int,
) -> Population:
    # Make sure the configurations are limited by the number of individuals
    # Recommend configurations have priority
    # Then priority of UEH_CONFIGURATIONS is based on the order of the list

    num_of_recommended_configurations = len(recommended_configurations)

    return [
        *recommended_configurations,
        *UEH_CONFIGURATIONS[
            0 : individuals_per_population - num_of_recommended_configurations
        ],
    ]
