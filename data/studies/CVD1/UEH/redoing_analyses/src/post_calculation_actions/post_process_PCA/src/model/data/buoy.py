# External imports
from typing import List, Any, Literal

# Internal imports
from utils.orcaflex import OrcaflexModel, OrcaflexObject
from utils.logger import get_logger
from .shared_types import Buoy

logger = get_logger(name=__name__)


def get_avaliable_buoys(model: OrcaflexModel, OrcFxAPI: Any) -> List[Buoy]:
    # AVALIABLE BUOYS ARE SORTED BY SUBMERGED MASS (FROM LOWEST TO HIGHEST)

    avaliable_buoys_objects: List[OrcaflexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Buoy3D
        and _get_buoy_type(obj) == 'avaliable'
    ]

    avaliable_buoy_link_objects: List[OrcaflexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Link
        and _get_buoy_link_type(obj) == 'avaliable'
    ]

    sea_water_density = model.environment.Density
    buoys: List[Buoy] = []
    for buoy_obj in avaliable_buoys_objects:
        print(buoy_obj)

        buoy_avaliable_buoy_link_objects = [
            buoy_link_obj
            for buoy_link_obj in avaliable_buoy_link_objects
            if buoy_link_obj.EndBConnection == buoy_obj.Name
        ]

        print(buoy_avaliable_buoy_link_objects)

        if len(buoy_avaliable_buoy_link_objects) != 1:
            raise ValueError(
                'An avaliable buoy must have exactly one link object. We do not accept double grab buoys as template.'
            )

        buoys.append(
            {
                'type': 'single_grab',
                'buoy_3D_object': buoy_obj,
                'link_objects': buoy_avaliable_buoy_link_objects,
                'min_distance_to_vcm_flange': buoy_avaliable_buoy_link_objects[
                    0
                ].EndAZ,
                'submerged_mass': buoy_obj.Volume * sea_water_density
                - buoy_obj.Mass,
            }
        )

    sorted_buoys = sorted(buoys, key=lambda buoy: buoy['submerged_mass'])
    return sorted_buoys


def get_used_buoys(model: OrcaflexModel, OrcFxAPI: Any) -> List[Buoy]:
    used_buoy_objects = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Buoy3D
        and _get_buoy_type(obj) == 'used'
    ]

    buoy_link_objects: List[OrcaflexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Link
        and _get_buoy_link_type(obj) == 'used'
    ]

    sea_water_density = model.environment.Density
    buoys: List[Buoy] = []
    for buoy_obj in used_buoy_objects:
        buoy_buoy_link_objects = [
            buoy_link_obj
            for buoy_link_obj in buoy_link_objects
            if buoy_link_obj.EndBConnection == buoy_obj.Name
        ]

        if len(buoy_buoy_link_objects) == 0:
            raise ValueError(
                'A used buoy must have at least one link object. It seems that there is something wrong with your model.'
            )

        if len(buoy_buoy_link_objects) > 2:
            raise ValueError(
                'A used buoy must have at most two link objects. We do not accept triple grab buoys.'
            )

        buoys.append(
            {
                'type': 'single_grab'
                if len(buoy_buoy_link_objects) == 1
                else 'double_grab',
                'buoy_3D_object': buoy_obj,
                'link_objects': buoy_buoy_link_objects,
                'min_distance_to_vcm_flange': min(
                    buoy_buoy_link_obj.EndAZ
                    for buoy_buoy_link_obj in buoy_buoy_link_objects
                ),
                'submerged_mass': buoy_obj.Volume * sea_water_density
                - buoy_obj.Mass,
            }
        )

    return buoys


BuoyType = Literal['used', 'avaliable', 'unknown']


def _get_buoy_type(obj: OrcaflexObject) -> BuoyType:
    # Example of template buoy: 0114kgf_Buoy
    # Example of used buoy: 0114kgf_Buoy1

    if 'Humpback' in obj.Name:
        return 'unknown'

    if obj.Name[-4:] == 'Buoy' and not obj.Name[-1].isdigit():
        # 0114kgf_Buoy
        return 'avaliable'

    if obj.Name[-4:] != 'Buoy' and obj.Name[-1].isdigit():
        # 0114kgf_Buoy1
        return 'used'

    return 'unknown'


def _get_buoy_link_type(obj: OrcaflexObject) -> BuoyType:
    # Example of template buoy: 0114kgf_BuoyLink
    # Example of used buoy: 0114kgf_BuoyLink1

    if obj.Name[-8:] == 'BuoyLink' and not obj.Name[-1].isdigit():
        # 0114kgf_BuoyLink
        return 'avaliable'

    if obj.Name[-8:] != 'BuoyLink' and obj.Name[-1].isdigit():
        # 0114kgf_BuoyLink1
        return 'used'

    return 'unknown'
