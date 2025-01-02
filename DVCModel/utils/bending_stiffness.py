# External imports
import OrcFxAPI  # type: ignore
from typing import List, TypedDict

# Internal imports
from .shared_types import LineSection
from .line import LineType


class BendingStiffnessData(TypedDict):
    bending_stiffness_obj: OrcFxAPI.OrcaFlexObject
    section: LineSection


def get_bending_stiffness_data(
    model: OrcFxAPI.Model,
    line_type: LineType,
) -> List[BendingStiffnessData]:
    # Examples

    # For PO/AN
    # PO_BS_FloAnnulus
    # PO_BS_DryAnnulus
    # PO_BS_FloAnnulus&BR
    # PO_BS_DryAnnulus&BR

    # For UEH
    # (no bending stiffness data for UEH line section)
    # UEH_DataSheet&BR

    bending_stiffness_data: List[BendingStiffnessData] = []

    for obj in model.objects:
        if not obj.type == OrcFxAPI.ObjectType.BendingStiffness:
            continue

        if not obj.Name.startswith(f'{line_type}_BS_') or obj.Name.startswith(
            f'{line_type}_Datasheet'
        ):
            continue

        section: LineSection = 'Line'
        if '&BR' in obj.Name:
            section = 'BendingRestrictor'

        bending_stiffness_data.append(
            {
                'bending_stiffness_obj': obj,
                'section': section,
            }
        )

    return bending_stiffness_data
