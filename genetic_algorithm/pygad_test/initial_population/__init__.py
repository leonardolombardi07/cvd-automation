# External imports
from typing import Tuple, List

# Internal imports
from DVCModel import Configuration
from ..shared_types import Individual
from ..constants import (
    NON_EXISTENT_POSITION,
    NON_EXISTENT_BUOY_SUBMERGED_MASS,
    NON_EXISTENT_DEADWEIGHT_MASS,
)
from .data import UEH_CONFIGURATIONS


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
        *UEH_CONFIGURATIONS[0:INDIVIDUALS_PER_POP -
                            num_of_recommended_configurations],
    ]

    for configuration in truncated_configurations:
        individual = _convert_configuration_to_individual(
            configuration=configuration,
        )
        population.append(individual)

    return population


def _convert_configuration_to_individual(
    configuration: Configuration,
) -> Individual:
    buoys = configuration['buoys']
    deadweights = configuration['deadweights']

    def _safe_get_buoy(index: int) -> Tuple[int, float]:
        try:
            buoy = buoys[index]
            position, submerged_mass = buoy[0], buoy[1]

            if type(position) is not int:
                raise TypeError(f"Invalid position type: {type(position)}")

            position_as_int = position
            return position_as_int, submerged_mass

        except IndexError:
            return (NON_EXISTENT_POSITION, NON_EXISTENT_BUOY_SUBMERGED_MASS)

    def _safe_get_deadweight(index: int) -> Tuple[int, float]:
        try:
            return deadweights[index]

        except IndexError:
            return (NON_EXISTENT_POSITION, NON_EXISTENT_DEADWEIGHT_MASS)

    return (
        # Buoy 1
        *_safe_get_buoy(0),

        # Buoy 2
        *_safe_get_buoy(1),

        # Buoy 3
        *_safe_get_buoy(2),

        # Deadweight 1
        *_safe_get_deadweight(0),

        # Deadweight 2
        *_safe_get_deadweight(1),
    )
