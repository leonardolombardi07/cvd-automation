# External imports
import OrcFxAPI  # type: ignore
from typing import Union, Literal

HumpbackSlingObjectName = Literal[
    'HumpbackSlingA',
    'HumpbackSlingB',
]


def safe_get_humpback_sling(
    model: OrcFxAPI.Model,
    object_name: HumpbackSlingObjectName,
) -> Union[OrcFxAPI.OrcaFlexObject, None]:
    try:
        return model[object_name]

    except Exception:
        # If it is CVD1, there's no humpback
        return None


def safe_get_humpback_link(
    model: OrcFxAPI.Model,
) -> Union[OrcFxAPI.OrcaFlexObject, None]:
    try:
        return model['HumpbackLink']

    except Exception:
        # If it is CVD1, there's no humpback
        return None


def adjust_humpback_link_length(
    humpback_link: OrcFxAPI.OrcaFlexObject, new_length: float
) -> None:
    # Leo: Maybe this is too abstracted... but at least the code is organized
    humpback_link.UnstretchedLength = new_length
