# External imports
from typing import List

# Internal imports
from utils.orcaflex import OrcaflexModel, OrcFxAPIType
from .shared_types import (
    OrcaflexModel,
    BendingStiffnessData,
    LineType,
    LineSection,
)


def get_bending_stiffness_data(
    model: OrcaflexModel, line_type: LineType, OrcFxAPI: OrcFxAPIType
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
