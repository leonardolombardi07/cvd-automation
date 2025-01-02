# External imports
from typing import List, Dict

# Internal imports
from ..shared_types import VesselName, AvaliableBuoy


# LLO: in the future, we might have a "get_vessel_avaliable_deadweights" here


def get_vessel_avaliable_buoys(
    vessel_name: VesselName,
) -> List[AvaliableBuoy]:
    vessel_avaliable_buoys_by_name: Dict[
        VesselName,
        List[AvaliableBuoy]
    ] = {
        'Seven Seas': [
            {'submerged_mass': 50, 'max_per_position': 3},
            {'submerged_mass': 100, 'max_per_position': 3},
            {'submerged_mass': 1000, 'max_per_position': 2},
        ],

        'Seven Waves': [
            {'submerged_mass': 50, 'max_per_position': 3},
            {'submerged_mass': 100, 'max_per_position': 3},
            {'submerged_mass': 115, 'max_per_position': 3},
            {'submerged_mass': 113, 'max_per_position': 3},
            {'submerged_mass': 500, 'max_per_position': 2},
            {'submerged_mass': 838, 'max_per_position': 2},
            {'submerged_mass': 1279, 'max_per_position': 2},
        ],

        'Seven Rio': [
            {'submerged_mass': 104, 'max_per_position': 3},
            {'submerged_mass': 754, 'max_per_position': 2},
            {'submerged_mass': 1151, 'max_per_position': 2},
        ],

        'Seven Sun': [
            {'submerged_mass': 114, 'max_per_position': 3},
            {'submerged_mass': 735, 'max_per_position': 2},
            {'submerged_mass': 1135, 'max_per_position': 2},
        ],

        'Seven Cruzeiro': [
            {'submerged_mass': 101, 'max_per_position': 3},
            {'submerged_mass': 751, 'max_per_position': 2},
            {'submerged_mass': 1154, 'max_per_position': 2},
        ],

        'PLSV 550t': [
            {'submerged_mass': 114, 'max_per_position': 3},
            {'submerged_mass': 754, 'max_per_position': 2},
            {'submerged_mass': 1154, 'max_per_position': 2},
        ],
    }

    return vessel_avaliable_buoys_by_name[vessel_name]
