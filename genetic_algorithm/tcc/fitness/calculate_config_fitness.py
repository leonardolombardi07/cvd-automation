# Internal imports
from DVCModel import Configuration
from ..shared_types import Number


BUOY_PENALTY = -50
DEADWEIGHT_PENALTY = -50


def calculate_config_fitness(
    config: Configuration,
) -> Number:
    return (
        len(config['buoys']) * BUOY_PENALTY
        + len(config['deadweights']) * DEADWEIGHT_PENALTY
    )
