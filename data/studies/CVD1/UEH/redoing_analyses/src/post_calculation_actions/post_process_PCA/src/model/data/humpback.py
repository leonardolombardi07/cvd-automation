# External imports
from typing import Union

# Internal imports
from utils.orcaflex import OrcaflexModel, OrcaflexObject


def safe_get_humpback_sling(
    model: OrcaflexModel,
    object_name: str,
) -> Union[OrcaflexObject, None]:
    try:
        return model[object_name]

    except:
        # If it is CVD1, there's no humpback
        return None


def safe_get_humpback_link(
    model: OrcaflexModel,
    object_name: str,
) -> Union[OrcaflexObject, None]:
    try:
        return model[object_name]

    except:
        # If it is CVD1, there's no humpback
        return None


def adjust_humpback_link_length(
    humpback_link: OrcaflexObject, new_length: float
) -> None:
    # Leo: Maybe this is too abstracted... but at least the code is organized
    humpback_link.UnstretchedLength = new_length
