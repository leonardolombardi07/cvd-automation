# External imports
from typing import Tuple

# Internal imports
from DVCModel import Configuration
from .constants import (
    NON_EXISTENT_POSITION,
    NON_EXISTENT_BUOY_SUBMERGED_MASS,
    NON_EXISTENT_DEADWEIGHT_MASS,
)
from .shared_types import Individual


def get_individual_as_configuration(ind: Individual) -> Configuration:
    """
    input:
    [-1, 114, 10, 114, 10, 114, 10, 0.12, 10, 0.12]

    Output:
    {
        'buoys': [(10, 114), (10, 114)],
        'deadweights': [(10, 0.12), (10, 0.12)]
    }

    """

    buoy_1 = (ind[0], ind[1])
    buoy_2 = (ind[2], ind[3])
    buoy_3 = (ind[4], ind[5])
    deadweight_1 = (ind[6], ind[7])
    deadweight_2 = (ind[8], ind[9])

    buoys = [buoy_1, buoy_2, buoy_3]
    deadweights = [deadweight_1, deadweight_2]

    filtered_buoys = [
        buoy
        for buoy in buoys
        if buoy[0] != NON_EXISTENT_POSITION
        and buoy[1] != NON_EXISTENT_BUOY_SUBMERGED_MASS
    ]

    filtered_deadweights = [
        deadweight
        for deadweight in deadweights
        if deadweight[0] != NON_EXISTENT_POSITION
        and deadweight[1] != NON_EXISTENT_DEADWEIGHT_MASS
    ]

    return {
        'buoys': filtered_buoys,  # type: ignore - we are currently not using double grab
        'deadweights': filtered_deadweights,
    }


def get_configuration_as_individual(
    configuration: Configuration,
) -> Individual:
    buoys = configuration['buoys']
    deadweights = configuration['deadweights']

    def _safe_get_buoy(index: int) -> Tuple[int, float]:
        try:
            buoy = buoys[index]
            position, submerged_mass = buoy[0], buoy[1]

            if type(position) is not int:
                raise TypeError(f'Invalid position type: {type(position)}')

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
