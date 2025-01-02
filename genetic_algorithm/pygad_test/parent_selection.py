# External imports
from pygad import GA
from pygad.utils.parent_selection import ParentSelection
import numpy as np
from numpy.typing import NDArray
from typing import List, Tuple

# Internal imports
from .shared_types import Fitness, Population


NUM_PARENTS_MATING = 2


def get_parent_selection_type():
    def parent_selection_function(  # type: ignore
        fitness: List[Fitness],
        num_parents: int,
        ga: GA,
    ) -> Tuple[
        Population,  # Parents
        NDArray[np.float64],  # Fitness of the parents
    ]:
        '''
        Adapted from docs:
        [...] Just create a Python function that accepts 3 parameters:
        1) The fitness values of the current population.
        2) The number of parents needed.
        3) The instance from the pygad.GA class. This instance helps to retrieve any property like population, gene_type, gene_space, etc.

        The function should return 2 outputs:

        1) The selected parents as a NumPy array. Its shape is equal to 
        (the number of selected parents, num_genes). 
        Note that the number of selected parents is equal to the value assigned to 
        the second input parameter.

        2) The indices of the selected parents inside the population. 
        It is a 1D list with length equal to the number of selected parents.

        See:
        https://pygad.readthedocs.io/en/latest/utils.html#user-defined-parent-selection-operator
        '''

        return ParentSelection.tournament_selection(  # type: ignore
            fitness=fitness,
            num_parents=num_parents,
        )

    return 'nsga2'
