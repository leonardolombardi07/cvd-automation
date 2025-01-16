# External imports
from typing import List

# Internal imports
from ..shared_types import Individual, Population
from DVCModel import (
    ConfigurationBuoyPosition,
    ConfigurationBuoy,
    ConfigurationDeadweight,
)


def human_readable_individual(individual: Individual) -> str:
    """Convert a configuration individual into a human-readable string.

    Args:
        individual: Configuration dictionary containing buoys and deadweights

    Returns:
        A formatted multi-line string describing the configuration
    """
    parts: List[str] = []

    # Add optional humpback start if present
    if 'humpback_start' in individual:
        parts.append(f"Humpback starts at: {individual['humpback_start']}")

    # Format buoys
    if individual['buoys']:
        buoy_strs = [_format_buoy(buoy) for buoy in individual['buoys']]
        parts.append('Buoys:')
        parts.extend(f'  • {buoy_str}' for buoy_str in buoy_strs)
    else:
        parts.append('No buoys')

    # Format deadweights
    if individual['deadweights']:
        deadweight_strs = [
            _format_deadweight(dw) for dw in individual['deadweights']
        ]
        parts.append('Deadweights:')
        parts.extend(f'  • {dw_str}' for dw_str in deadweight_strs)
    else:
        parts.append('No deadweights')

    return '\n'.join(parts)


def human_readable_population(population: Population) -> str:
    """Convert a population of configurations into a human-readable string.

    Args:
        population: Sequence of configuration individuals

    Returns:
        A formatted string describing all configurations in the population
    """
    if not population:
        return 'Empty population'

    parts: List[str] = []
    for i, individual in enumerate(population, 1):
        parts.append(f'Configuration {i}:')
        parts.append(human_readable_individual(individual))
        parts.append('')  # Empty line between configurations

    return '\n'.join(parts[:-1])  # Remove trailing newline


def _format_buoy(buoy: ConfigurationBuoy) -> str:
    """Format a single buoy configuration into a human-readable string.

    Args:
        buoy: Tuple of (position, submerged_mass)

    Returns:
        A string describing the buoy configuration
    """
    position, mass = buoy
    return f'Buoy at {_format_buoy_position(position)} with {mass}kg submerged mass'


def _format_buoy_position(position: ConfigurationBuoyPosition) -> str:
    """Format a buoy position into a human-readable string.

    Args:
        position: Either a single integer (single grab) or tuple of integers (double grab)

    Returns:
        A string describing the buoy position(s)
    """
    if isinstance(position, tuple):
        return f'positions {position[0]}-{position[1]}'
    return f'position {position}'


def _format_deadweight(deadweight: ConfigurationDeadweight) -> str:
    """Format a single deadweight configuration into a human-readable string.

    Args:
        deadweight: Tuple of (position, mass)

    Returns:
        A string describing the deadweight configuration
    """
    position, mass = deadweight
    return f'Deadweight at position {position} with {mass}te mass'
