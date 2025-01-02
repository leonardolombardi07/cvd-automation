# External imports
import OrcFxAPI  # type: ignore
from typing import List, TypedDict

# Internal imports
from .shared_types import LineSection
from .line import LineType


class LineTypeObjectData(TypedDict):
    line_type_object: OrcFxAPI.OrcaFlexObject
    section: LineSection


def get_line_types(
    model: OrcFxAPI.Model,
    line_type: LineType,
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
