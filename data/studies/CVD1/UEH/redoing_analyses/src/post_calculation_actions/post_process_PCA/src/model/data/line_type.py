# External imports
from typing import List

# Internal imports
from utils.orcaflex import OrcaflexModel, OrcFxAPIType
from .shared_types import LineTypeObjectData, LineType, LineSection


def get_line_types(
    model: OrcaflexModel, line_type: LineType, OrcFxAPI: OrcFxAPIType
) -> List[LineTypeObjectData]:
    # Examples
    # PO_Line
    # PO_Line&BR

    line_types: List[LineTypeObjectData] = []

    for obj in model.objects:
        if not obj.type == OrcFxAPI.ObjectType.LineType:
            continue

        if not obj.Name.startswith(f'{line_type}_'):
            continue

        section: LineSection = 'Line'

        if 'Line' in obj.Name:
            section = 'Line'

        elif '&BR' in obj.Name:
            section = 'BendingRestrictor'

        elif '_Connector' in obj.Name:
            section = 'Connector'

        elif '_Adapter' in obj.Name:
            section = 'Adapter'

        line_types.append(
            {
                'line_type_object': obj,
                'section': section,
            }
        )

    return line_types
