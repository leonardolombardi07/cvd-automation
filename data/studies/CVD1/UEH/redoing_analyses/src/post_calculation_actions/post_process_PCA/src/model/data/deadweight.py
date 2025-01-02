# External imports
from typing import List

# Internal imports
from utils.orcaflex import OrcaflexModel, OrcaflexObject
from .shared_types import Deadweight


DEADWEIGHT_CLUMP_TYPE_OBJ_NAME = 'DeadWeight'


def get_used_deadweights(
    model: OrcaflexModel, line: OrcaflexObject
) -> List[Deadweight]:
    deadweight_clump_type_obj = model[DEADWEIGHT_CLUMP_TYPE_OBJ_NAME]

    deadweights: List[Deadweight] = []
    for i in range(line.NumberOfAttachments):
        if line.AttachmentType[i] != DEADWEIGHT_CLUMP_TYPE_OBJ_NAME:
            continue

        deadweights.append(
            {
                'clump_type_object': deadweight_clump_type_obj,
                'distance_to_vcm_flange': line.Attachmentz[i],
                'mass': deadweight_clump_type_obj.Mass,
            }
        )

    return deadweights


def get_avaliable_deadweights(model: OrcaflexModel) -> List[Deadweight]:
    # We expect only one deadweight clump type object
    # AVALIABLE DEADWEIGHTS ARE SORTED BY MASS (FROM LOWEST TO HIGHEST)
    deadweight_clump_type_obj = model[DEADWEIGHT_CLUMP_TYPE_OBJ_NAME]
    return [
        {
            'clump_type_object': deadweight_clump_type_obj,
            'distance_to_vcm_flange': 0.0,
            'mass': deadweight_clump_type_obj.Mass,
        }
    ]
