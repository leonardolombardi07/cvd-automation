# External imports
from pygad import GA
from pygad.utils.crossover import Crossover
from typing import Tuple

# Internal imports
from .shared_types import Population, Offspring


def get_crossover_type():
    def crossover_function(  # type: ignore
        parents: Population,
        offspring_size: Tuple[
            int,  # Offspring size
            int,  # Number of genes
        ],
        ga_instance: GA
    ) -> Offspring:
        '''Adapted from docs:
        The user-defined crossover function is a Python function that accepts 3 parameters:

        1) The selected parents.
        2) The size of the offspring as a tuple of 2 numbers: 
        (the offspring size, number of genes).
        3) The instance from the pygad.GA class.
        This instance helps to retrieve any property like population, gene_type, gene_space, etc.

        This function should return a NumPy array of shape equal to the value passed to 
        the second parameter.
        '''

        return Crossover.single_point_crossover(  # type: ignore
            parents=parents,
            offspring_size=offspring_size,
        )

    return 'single_point'
