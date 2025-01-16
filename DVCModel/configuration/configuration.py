# Reexports
# from .dredging import *

# External imports
import OrcFxAPI  # type: ignore
import math
import logging

# Internal imports
from ..shared_types import (
    Configuration,
    ConfigurationBuoy,
    ConfigurationDeadweight,
    ConfigurationBuoySubmergedMassMatchStrategy,
    ConfigurationDeadweightMassMatchStrategy,
)
from ..utils import (
    get_line,
    get_model_avaliable_buoys,
    get_model_used_buoys,
    get_model_avaliable_deadweights,
    get_model_used_deadweights,
    get_analysis_type,
    safe_get_humpback_sling,
)


DEFAULT_HUMPBACK_START = 13  # m
DEFAULT_DISTANCE_BETWEEN_HUMPBACK_SLINGS = 3  # m
ABS_TOL_TO_COMPARE_BUOY_AND_DEADWEIGHT = 0.1  # m


logger = logging.getLogger(name=__name__)


def get_model_configuration(
    model: OrcFxAPI.Model,
) -> Configuration:
    model_buoys = get_model_used_buoys(
        model=model,
    )
    model_deadweights = get_model_used_deadweights(
        model=model,
        line=get_line(model=model),
    )

    return {
        'buoys': [
            (buoy['position'], buoy['submerged_mass']) for buoy in model_buoys
        ],
        'deadweights': [
            (deadweight['position'], deadweight['mass'])
            for deadweight in model_deadweights
        ],
    }


def set_model_to_configuration(
    model: OrcFxAPI.Model,
    config: Configuration,
    buoy_submerged_mass_match_strategy: ConfigurationBuoySubmergedMassMatchStrategy = 'exact',
    deadweight_mass_match_strategy: ConfigurationDeadweightMassMatchStrategy = 'exact',
) -> OrcFxAPI.Model:
    _reset_model(
        model=model,
    )

    for buoy in config['buoys']:
        _add_buoy(
            model=model,
            buoy=buoy,
            submerged_mass_match_strategy=buoy_submerged_mass_match_strategy,
        )

    line = get_line(model=model)
    line.NumberOfAttachments = len(config['deadweights'])
    for index, deadweight in enumerate(config['deadweights']):
        _add_deadweight(
            model=model,
            deadweight=deadweight,
            index=index,
            mass_match_strategy=deadweight_mass_match_strategy,
        )

    analysis_type = get_analysis_type(model=model)

    if analysis_type == 'CVD1a' and 'humpback_start' in config:
        raise ValueError(
            'Humpback start position is not required for a CVD1a analysis variation config'
        )

    if analysis_type == 'CVD2a':
        humpback_start = config.get('humpback_start', None)
        if humpback_start is None:
            raise ValueError(
                'Humpback start position is required for a CVD2a analysis configuration'
            )

        humpback_sling_A = safe_get_humpback_sling(
            model=model,
            object_name='HumpbackSlingA',
        )
        humpback_sling_B = safe_get_humpback_sling(
            model=model,
            object_name='HumpbackSlingB',
        )

        if humpback_sling_A is None or humpback_sling_B is None:
            raise ValueError(
                'Humpback slings are not present in the model. They are required for a CVD2a analysis configuration'
            )

        humpback_sling_A.EndBZ = humpback_start
        humpback_sling_B.EndBZ = (
            humpback_start + DEFAULT_DISTANCE_BETWEEN_HUMPBACK_SLINGS
        )

    return model


def _reset_model(
    model: OrcFxAPI.Model,
) -> None:
    # Remove all previous buoys, deadweights, dredging, heave-up, etc...
    # Essentially, we need to reset the model to its original state before adding the variations
    # TODO:
    #  - Remove dredging
    #  - Reset heave-up
    #  - Reset humpback

    _reset_model_deadweights(
        model=model,
    )

    # Reset used buoys
    used_buoys = get_model_used_buoys(
        model=model,
    )
    for buoy in used_buoys:
        model.DestroyObject(buoy['buoy_3D_object'])
        for link_obj in buoy['link_objects']:
            model.DestroyObject(link_obj)

    # Reset humpback position, if any
    humpback_sling_A = safe_get_humpback_sling(
        model=model,
        object_name='HumpbackSlingA',
    )
    humpback_sling_B = safe_get_humpback_sling(
        model=model,
        object_name='HumpbackSlingB',
    )
    if humpback_sling_A is not None and humpback_sling_B is not None:
        humpback_sling_A.EndBZ = DEFAULT_HUMPBACK_START
        humpback_sling_B.EndBZ = (
            DEFAULT_HUMPBACK_START + DEFAULT_DISTANCE_BETWEEN_HUMPBACK_SLINGS
        )


def _reset_model_deadweights(
    model: OrcFxAPI.Model,
) -> None:
    line = get_line(model=model)
    line.NumberOfAttachments = 0


def _add_buoy(
    model: OrcFxAPI.Model,
    buoy: ConfigurationBuoy,
    submerged_mass_match_strategy: ConfigurationBuoySubmergedMassMatchStrategy,
) -> None:
    line = get_line(model=model)
    analysis_type = get_analysis_type(model=model)

    position = buoy[0]
    submerged_mass = buoy[1]

    if submerged_mass_match_strategy == 'exact':
        try:
            avaliable_buoy = [
                avaliable_buoy
                for avaliable_buoy in get_model_avaliable_buoys(model=model)
                if math.isclose(
                    # Buoy values can become
                    # 0.11400000000000007,  0.7539999999999931, etc...
                    # when converted to float, so we need to use math.isclose
                    submerged_mass,
                    avaliable_buoy['submerged_mass'],
                    abs_tol=ABS_TOL_TO_COMPARE_BUOY_AND_DEADWEIGHT,
                )
            ][0]  # This will raise an exception if the buoy is not found

        except Exception as exception:
            logger.error(f'Buoy not found in model: {exception}')
            logger.error(f'Submerged mass: {submerged_mass}')
            raise exception

    elif submerged_mass_match_strategy == 'nearest':
        # Find the closest buoy to the given submerged mass
        avaliable_buoys = get_model_avaliable_buoys(model=model)
        closest_buoy = min(
            avaliable_buoys,
            key=lambda avaliable_buoy: abs(
                submerged_mass - avaliable_buoy['submerged_mass']
            ),
        )
        avaliable_buoy = closest_buoy

    else:
        raise ValueError(
            f'Unknown buoy submerged mass match strategy: {submerged_mass_match_strategy}'
        )

    avaliable_buoy_obj = avaliable_buoy['buoy_3D_object']
    avaliable_buoy_link_obj = avaliable_buoy['link_objects'][0]

    cloned_buoy_obj = avaliable_buoy_obj.CreateClone()

    if isinstance(position, int):
        # Single grab
        positions = [position]
    else:
        # Double grab
        positions = [position[0], position[1]]

    for position in positions:
        cloned_link_obj = avaliable_buoy_link_obj.CreateClone()
        cloned_link_obj.EndAConnection = line.Name
        cloned_link_obj.EndBConnection = cloned_buoy_obj.Name
        cloned_link_obj.EndAzRelativeTo = (
            'End B' if analysis_type == 'CVD1a' else 'End A'
        )
        cloned_link_obj.EndAZ = position


def _add_deadweight(
    model: OrcFxAPI.Model,
    deadweight: ConfigurationDeadweight,
    index: int,
    mass_match_strategy: ConfigurationDeadweightMassMatchStrategy,
) -> None:
    analysis_type = get_analysis_type(model=model)

    position = deadweight[0]
    mass = deadweight[1]

    line = get_line(model=model)

    if mass_match_strategy == 'exact':
        try:
            avaliable_deadweights = get_model_avaliable_deadweights(model=model)

            avaliable_deadweight = [
                avaliable_deadweight
                for avaliable_deadweight in avaliable_deadweights
                if math.isclose(
                    mass,
                    avaliable_deadweight['mass'],
                    abs_tol=ABS_TOL_TO_COMPARE_BUOY_AND_DEADWEIGHT,
                )
            ][0]  # This will raise an exception if the deadweight is not found

        except Exception as exception:
            logger.error(f'Deadweight not found in model: {exception}')
            logger.error(f'Mass: {mass}')
            raise exception

    elif mass_match_strategy == 'nearest':
        # Find the closest deadweight to the given mass
        avaliable_deadweights = get_model_avaliable_deadweights(model=model)
        closest_deadweight = min(
            avaliable_deadweights,
            key=lambda avaliable_deadweight: abs(
                mass - avaliable_deadweight['mass']
            ),
        )
        avaliable_deadweight = closest_deadweight

    else:
        raise ValueError(
            f'Unknown deadweight mass match strategy: {mass_match_strategy}'
        )

    clump_type_obj = avaliable_deadweight['clump_type_object']
    line.AttachmentType[index] = clump_type_obj.Name
    line.AttachmentzRelativeTo[index] = (
        'End B' if analysis_type == 'CVD1a' else 'End A'
    )
    line.Attachmentz[index] = position
