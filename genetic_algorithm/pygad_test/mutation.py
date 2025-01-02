# External imports
from pygad import GA
from pygad.utils.mutation import Mutation

# Internal imports
from .shared_types import Offspring


def get_mutation_type():
    def mutation_function(  # type: ignore
        offspring: Offspring,
        ga: GA
    ) -> Offspring:
        '''Adapted from docs:
        A user-defined mutation function/operator can be created the same way a 
        custom crossover operator/function is created. 

        Simply, it is a Python function that accepts 2 parameters:
        The offspring to be mutated.

        1) The instance from the pygad.GA class. 
        2) This instance helps to retrieve any property like population, gene_type, gene_space, etc.

        And it should return the mutated offspring.
        '''

        return Mutation.mutation_by_space(  # type: ignore
            offspring=offspring,
        )

    return 'random'
