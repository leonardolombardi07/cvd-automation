# External imports
import numpy as np
from typing import Tuple, Union
from numpy.typing import NDArray

Number = Union[int, float]

BuoyPositionGene = int
BuoySubmergedMassGene = Number

DeadweightPositionGene = int
DeadweightMassGene = Number

Individual = Tuple[
    # Buoy 1
    BuoyPositionGene,
    BuoySubmergedMassGene,

    # Buoy 2
    BuoyPositionGene,
    BuoySubmergedMassGene,

    # Buoy 3
    BuoyPositionGene,
    BuoySubmergedMassGene,

    # Deadweight 1
    DeadweightPositionGene,
    DeadweightMassGene,

    # Deadweight 2
    DeadweightPositionGene,
    DeadweightMassGene,
]

Population = NDArray[np.float64]
'''Example:
[[  3.         114.          10.         114.97885536  -1.
    0.          -1.           0.          -1.           0.97362908]
 [  3.         114.          10.         114.97885536  -1.
    0.          -0.94262517   0.          -1.           0.97362908]
 [  3.         114.          10.10629165 114.97885536  -1.
    0.          -1.           0.          -1.           0.97362908]
 [  3.7032993  114.93620703  10.         114.97885536  -1.
    0.          -0.50076104   0.          -1.           0.        ]]'''
Offspring = Population

Fitness = Tuple[
    # Configuration fitness:
    # Measures how operational the configuration is
    Number,

    # Results fitness
    # Measures how "valid" the model is, according to results criteria
    Number,
]
