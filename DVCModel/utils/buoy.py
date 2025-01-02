# External imports
import OrcFxAPI  # type: ignore
from typing import List, Literal, TypedDict, Union, Tuple
import logging


logger = logging.getLogger(name=__name__)


class ModelBuoy(TypedDict):
    type: Literal['single_grab', 'double_grab']
    link_objects: List[OrcFxAPI.OrcaFlexObject]
    buoy_3D_object: OrcFxAPI.OrcaFlexObject
    position: Union[
        int,  # Single grab buoy
        Tuple[int, int],  # Double grab buoy
    ]
    submerged_mass: float  # kgf


def get_model_avaliable_buoys(model: OrcFxAPI.Model) -> List[ModelBuoy]:
    # AVALIABLE BUOYS ARE SORTED BY SUBMERGED MASS (FROM LOWEST TO HIGHEST)

    avaliable_buoys_objects: List[OrcFxAPI.OrcaFlexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Buoy3D
        and _get_buoy_type(obj) == 'avaliable'
    ]

    avaliable_buoy_link_objects: List[OrcFxAPI.OrcaFlexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Link
        and _get_buoy_link_type(obj) == 'avaliable'
    ]

    sea_water_density = model.environment.Density
    buoys: List[ModelBuoy] = []
    for buoy_obj in avaliable_buoys_objects:
        buoy_avaliable_buoy_link_objects = [
            buoy_link_obj
            for buoy_link_obj in avaliable_buoy_link_objects
            if buoy_link_obj.EndBConnection == buoy_obj.Name
        ]

        if len(buoy_avaliable_buoy_link_objects) != 1:
            raise ValueError(
                'An avaliable buoy must have exactly one link object. We do not accept double grab buoys as template.'
            )

        buoys.append(
            {
                'type': 'single_grab',
                'buoy_3D_object': buoy_obj,
                'link_objects': buoy_avaliable_buoy_link_objects,
                'position': buoy_avaliable_buoy_link_objects[0].EndAZ,
                'submerged_mass': 1000
                * (buoy_obj.Volume * sea_water_density - buoy_obj.Mass),
            }
        )

    sorted_buoys = sorted(buoys, key=lambda buoy: buoy['submerged_mass'])
    return sorted_buoys


def get_model_used_buoys(model: OrcFxAPI.Model) -> List[ModelBuoy]:
    used_buoy_objects = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Buoy3D
        and _get_buoy_type(obj) == 'used'
    ]

    buoy_link_objects: List[OrcFxAPI.OrcaFlexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Link
        and _get_buoy_link_type(obj) == 'used'
    ]

    sea_water_density = model.environment.Density
    buoys: List[ModelBuoy] = []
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
                'position': buoy_buoy_link_objects[0].EndAZ
                if len(buoy_buoy_link_objects) == 1
                else (
                    buoy_buoy_link_objects[0].EndAZ,
                    buoy_buoy_link_objects[1].EndAZ,
                ),
                'submerged_mass': 1000
                * (buoy_obj.Volume * sea_water_density - buoy_obj.Mass),
            }
        )

    return buoys


BuoyType = Literal['used', 'avaliable', 'unknown']


def _get_buoy_type(obj: OrcFxAPI.OrcaFlexObject) -> BuoyType:
    # Example of template buoy: 0114kgf_Buoy
    # Example of used buoy: 0114kgf_Buoy1

    if obj.Name[-4:] == 'Buoy' and not obj.Name[-1].isdigit():
        # 0114kgf_Buoy
        return 'avaliable'

    if obj.Name[-4:] != 'Buoy' and obj.Name[-1].isdigit():
        # 0114kgf_Buoy1
        return 'used'

    return 'unknown'


def _get_buoy_link_type(obj: OrcFxAPI.OrcaFlexObject) -> BuoyType:
    # Example of template buoy: 0114kgf_BuoyLink
    # Example of used buoy: 0114kgf_BuoyLink1

    if obj.Name[-8:] == 'BuoyLink' and not obj.Name[-1].isdigit():
        # 0114kgf_BuoyLink
        return 'avaliable'

    if obj.Name[-8:] != 'BuoyLink' and obj.Name[-1].isdigit():
        # 0114kgf_BuoyLink1
        return 'used'

    return 'unknown'
