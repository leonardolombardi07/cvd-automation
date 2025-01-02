# External imports
import OrcFxAPI  # type: ignore
from typing import List, TypedDict


class ModelDeadweight(TypedDict):
    clump_type_object: OrcFxAPI.OrcaFlexObject
    position: int
    mass: float


DEADWEIGHT_CLUMP_TYPE_OBJ_NAME = 'DeadWeight'


def get_model_used_deadweights(
    model: OrcFxAPI.Model, line: OrcFxAPI.OrcaFlexObject
) -> List[ModelDeadweight]:
    deadweight_clump_type_obj = model[DEADWEIGHT_CLUMP_TYPE_OBJ_NAME]

    deadweights: List[ModelDeadweight] = []
    for i in range(line.NumberOfAttachments):
        if line.AttachmentType[i] != DEADWEIGHT_CLUMP_TYPE_OBJ_NAME:
            continue

        deadweights.append(
            {
                'clump_type_object': deadweight_clump_type_obj,
                'position': line.Attachmentz[i],
                'mass': deadweight_clump_type_obj.Mass,
            }
        )

    return deadweights


def get_model_avaliable_deadweights(
    model: OrcFxAPI.Model,
) -> List[ModelDeadweight]:
    # We expect only one deadweight clump type object
    # AVALIABLE DEADWEIGHTS ARE SORTED BY MASS (FROM LOWEST TO HIGHEST)
    deadweight_clump_type_obj = model[DEADWEIGHT_CLUMP_TYPE_OBJ_NAME]
    return [
        {
            'clump_type_object': deadweight_clump_type_obj,
            'position': 0,
            'mass': deadweight_clump_type_obj.Mass,
        }
    ]
