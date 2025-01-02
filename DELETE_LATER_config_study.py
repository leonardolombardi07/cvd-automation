# External imports
import OrcFxAPI  # type: ignore
import time
import json
import logging
import math
import concurrent.futures as cf
import os
from typing import List, cast, Literal, TypedDict, Union, Tuple


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('output.log'),
        logging.StreamHandler(),
    ]
)

Number = Union[float, int]


ConfigurationBuoyPosition = Union[
    int,  # Single grab buoy
    Tuple[int, int],  # Double grab buoy
]


class ConfigurationBuoy(TypedDict):
    submerged_mass: Number
    position: ConfigurationBuoyPosition


class ConfigurationDeadweight(TypedDict):
    mass: Number
    position: int


class Configuration(TypedDict):
    buoys: List[ConfigurationBuoy]
    deadweights: List[ConfigurationDeadweight]


class LengthIteration(TypedDict):
    length: float
    length_as_water_depth_ratio: float
    vcm_rotation_2_angle: Union[float, None]
    line_vertical_seabed_clearance: Union[float, None]


class ConfigIteration(TypedDict):
    config: Configuration
    length_iterations: List[LengthIteration]


BASE_MODEL_ABS_PATH = r'C:\software\DVCModel\data\studies\CVD1\UEH\0694\CA-ANA-CVD1-550T-0694_CVD1a_C1_pos1.dat'

CONFIGURATIONS: List[Configuration] = [
    {
        'buoys': [],
        'deadweights': [],
    },

    {
        'buoys': [
            {
                'submerged_mass': 114,
                'position': 3,
            },
        ],
        'deadweights': [],
    },

    {
        'buoys': [
            {
                'submerged_mass': 114,
                'position': 3,
            },

            {
                'submerged_mass': 114,
                'position': 6,
            }
        ],

        'deadweights': [],
    },

    {
        'buoys': [
            {
                'submerged_mass': 114,
                'position': 3,
            },

            {
                'submerged_mass': 114,
                'position': 6,
            }
        ],

        'deadweights': [],
    },

    {
        'buoys': [
            {
                'submerged_mass': 114,
                'position': 3,
            },

            {
                'submerged_mass': 114,
                'position': 6,
            },

            {
                'submerged_mass': 114,
                'position': 9,
            }
        ],

        'deadweights': [],
    },

    {
        'buoys': [],
        'deadweights': [
            {
                'mass': 0.12,
                'position': 3,
            }
        ],
    },

    {
        'buoys': [],
        'deadweights': [
            {
                'mass': 0.12,
                'position': 3,
            },

            {
                'mass': 0.12,
                'position': 6,
            }
        ],
    },
]

LENGTH_TO_WATER_DEPTH_RATIOS: List[float] = [
    0.9,
    0.92,
    0.94,
    0.96,
    0.98,
    1.0,
]


logger = logging.getLogger(name=__name__)


def config_impact_on_length_rotation_curve_study(model: OrcFxAPI.Model) -> None:
    configured_models = _create_configured_models(
        model=model,
    )

    data: List[ConfigIteration] = []

    with cf.ThreadPoolExecutor(
        max_workers=(os.cpu_count() or 4) - 1
    ) as executor:
        for config_iteration in executor.map(
            _run_configured_model, # TODO: this will raise
            configured_models,
        ):
            data.append(config_iteration)

    with open('output.json', 'w') as file:
        json.dump(data, file)


class ConfiguredModel(TypedDict):
    path: str
    config: Configuration


def _create_configured_models(
    model: OrcFxAPI.Model,
) -> List[ConfiguredModel]:
    configured_models: List[ConfiguredModel] = []
    for index, config in enumerate(CONFIGURATIONS):
        config_number = index + 1

        set_model_to_configuration(
            model=model,
            config=config,
        )

        model_path = f'config_{config_number}.yml'

        model.SaveData(  # type: ignore
            filename=model_path
        )

        configured_models.append({
            'path': model_path,
            'config': config,
        })

    return configured_models


def _run_configured_model(model_path: str, config: Configuration) -> ConfigIteration:
    logger.info(f'Running model from path: {model_path}')
    logger.info(f'Config: {json.dumps(config, indent=4)}')

    model = OrcFxAPI.Model(
        filename=model_path,
        threadCount=1,
    )
    line = get_line(model=model)
    water_depth = model.environment.WaterDepth

    config_iteration: ConfigIteration = {
        'config': config,
        'length_iterations': [],
    }

    length_iterations = config_iteration['length_iterations']

    for length_ratio in LENGTH_TO_WATER_DEPTH_RATIOS:
        logger.info(
            f'Running model {model_path} with length ratio: {length_ratio}')
        length = water_depth * length_ratio
        adjust_line_length(line=line, new_length=length)

        try:
            try_to_calculate_statics_until_convergence(model=model)

            vcm_rotation_2_angle = get_vcm_rotation_2_angle(model=model)
            line_vertical_seabed_clearance = get_line_vertical_seabed_clearance(
                model=model
            )

            length_iterations.append({
                'length': length,
                'length_as_water_depth_ratio': length_ratio,
                'vcm_rotation_2_angle': vcm_rotation_2_angle,
                'line_vertical_seabed_clearance': line_vertical_seabed_clearance,
            })

            logger.info(
                f'Finished running model {model_path} with length ratio: {length_ratio}')
            logger.info(
                f'angle: {vcm_rotation_2_angle}; clearance: {line_vertical_seabed_clearance}')

        except Exception as exception:
            logger.error(
                f'Error while running model {model_path} with length ratio: {length_ratio}')
            logger.error(exception)

            length_iterations.append({
                'length': length,
                'length_as_water_depth_ratio': length_ratio,
                'vcm_rotation_2_angle': None,
                'line_vertical_seabed_clearance': None,
            })

    return config_iteration


################# CONFIGURATIONS #################

def set_model_to_configuration(
    model: OrcFxAPI.Model,
    config: Configuration,
) -> None:
    _reset_model(
        model=model,
    )

    for buoy in config['buoys']:
        _add_buoy(
            model=model,
            buoy=buoy,
        )

    line = get_line(model=model)
    line.NumberOfAttachments = len(config['deadweights'])
    for index, deadweight in enumerate(config['deadweights']):
        _add_deadweight(
            model=model,
            deadweight=deadweight,
            index=index,
        )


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


def _reset_model_deadweights(
    model: OrcFxAPI.Model,
) -> None:
    line = get_line(model=model)
    line.NumberOfAttachments = 0


ABS_TOL_TO_COMPARE_BUOY_AND_DEADWEIGHT = 0.1  # m


def _add_buoy(
    model: OrcFxAPI.Model,
    buoy: ConfigurationBuoy,
) -> None:
    line = get_line(model=model)
    analysis_type = 'CVD1a'  # get_analysis_type(model=model)

    avaliable_buoy = [
        avaliable_buoy
        for avaliable_buoy in get_model_avaliable_buoys(model=model)
        if math.isclose(
            # Buoy values can become
            # 0.11400000000000007,  0.7539999999999931, etc...
            # when converted to float, so we need to use math.isclose
            buoy['submerged_mass'],
            avaliable_buoy['submerged_mass'],
            abs_tol=ABS_TOL_TO_COMPARE_BUOY_AND_DEADWEIGHT,
        )
    ][0]  # This will raise an exception if the buoy is not found

    avaliable_buoy_obj = avaliable_buoy['buoy_3D_object']
    avaliable_buoy_link_obj = avaliable_buoy['link_objects'][0]

    cloned_buoy_obj = avaliable_buoy_obj.CreateClone()

    if isinstance(buoy['position'], int):
        positions = [buoy['position']]
    else:
        positions = [
            buoy['position'][0],
            buoy['position'][1]
        ]

    for position in positions:
        cloned_link_obj = avaliable_buoy_link_obj.CreateClone()
        cloned_link_obj.EndAConnection = line.Name
        cloned_link_obj.EndBConnection = cloned_buoy_obj.Name
        cloned_link_obj.EndAzRelativeTo = 'End B' if analysis_type == 'CVD1a' else 'End A'
        cloned_link_obj.EndAZ = position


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
        if obj.type == OrcFxAPI.ObjectType.Buoy3D and
        _get_buoy_type(obj) == 'avaliable'
    ]

    avaliable_buoy_link_objects: List[OrcFxAPI.OrcaFlexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Link and
        _get_buoy_link_type(obj) == 'avaliable'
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
                'An avaliable buoy must have exactly one link object. We do not accept double grab buoys as template.')

        buoys.append({
            'type': 'single_grab',
            'buoy_3D_object': buoy_obj,
            'link_objects': buoy_avaliable_buoy_link_objects,
            'position': buoy_avaliable_buoy_link_objects[0].EndAZ,
            'submerged_mass': 1000 * (buoy_obj.Volume*sea_water_density - buoy_obj.Mass),
        })

    sorted_buoys = sorted(buoys, key=lambda buoy: buoy['submerged_mass'])
    return sorted_buoys


def get_model_used_buoys(model: OrcFxAPI.Model) -> List[ModelBuoy]:
    used_buoy_objects = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Buoy3D and
        _get_buoy_type(obj) == 'used'
    ]

    buoy_link_objects: List[OrcFxAPI.OrcaFlexObject] = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.Link and
        _get_buoy_link_type(obj) == 'used'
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
                'A used buoy must have at least one link object. It seems that there is something wrong with your model.')

        if len(buoy_buoy_link_objects) > 2:
            raise ValueError(
                'A used buoy must have at most two link objects. We do not accept triple grab buoys.')

        buoys.append({
            'type': 'single_grab' if len(buoy_buoy_link_objects) == 1 else 'double_grab',
            'buoy_3D_object': buoy_obj,
            'link_objects': buoy_buoy_link_objects,
            'position': buoy_buoy_link_objects[0].EndAZ if len(buoy_buoy_link_objects) == 1 else (
                buoy_buoy_link_objects[0].EndAZ,
                buoy_buoy_link_objects[1].EndAZ,
            ),
            'submerged_mass': 1000 * (buoy_obj.Volume*sea_water_density - buoy_obj.Mass),
        })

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


class ModelDeadweight(TypedDict):
    clump_type_object: OrcFxAPI.OrcaFlexObject
    position: int
    mass: float


DEADWEIGHT_CLUMP_TYPE_OBJ_NAME = 'DeadWeight'


def get_model_used_deadweights(
    model: OrcFxAPI.Model,
    line: OrcFxAPI.OrcaFlexObject
) -> List[ModelDeadweight]:
    deadweight_clump_type_obj = model[DEADWEIGHT_CLUMP_TYPE_OBJ_NAME]

    deadweights: List[ModelDeadweight] = []
    for i in range(line.NumberOfAttachments):
        if line.AttachmentType[i] != DEADWEIGHT_CLUMP_TYPE_OBJ_NAME:
            continue

        deadweights.append({
            'clump_type_object': deadweight_clump_type_obj,
            'position': line.Attachmentz[i],
            'mass': deadweight_clump_type_obj.Mass,
        })

    return deadweights


def get_model_avaliable_deadweights(model: OrcFxAPI.Model) -> List[ModelDeadweight]:
    # We expect only one deadweight clump type object
    # AVALIABLE DEADWEIGHTS ARE SORTED BY MASS (FROM LOWEST TO HIGHEST)
    deadweight_clump_type_obj = model[DEADWEIGHT_CLUMP_TYPE_OBJ_NAME]
    return [{
        'clump_type_object': deadweight_clump_type_obj,
        'position': 0,
        'mass': deadweight_clump_type_obj.Mass,
    }]


def _add_deadweight(
    model: OrcFxAPI.Model,
    deadweight: ConfigurationDeadweight,
    index: int
) -> None:
    analysis_type = 'CVD1a'  # get_analysis_type(model=model)

    line = get_line(model=model)

    avaliable_deadweight = [
        avaliable_deadweight
        for avaliable_deadweight in get_model_avaliable_deadweights(model=model)
        if math.isclose(
            avaliable_deadweight['mass'],
            deadweight['mass'],
            abs_tol=ABS_TOL_TO_COMPARE_BUOY_AND_DEADWEIGHT,
        )
    ][0]  # This will raise an exception if the deadweight is not found

    clump_type_obj = avaliable_deadweight['clump_type_object']
    line.AttachmentType[index] = clump_type_obj.Name
    line.AttachmentzRelativeTo[index] = 'End B' if analysis_type == 'CVD1a' else 'End A'
    line.Attachmentz[index] = deadweight['position']

################## RESULTS ##################


def get_vcm_rotation_2_angle(model: OrcFxAPI.Model) -> float:
    vcm = get_vcm(model=model)
    return vcm.StaticResult('Rotation 2')  # type: ignore


def get_line_vertical_seabed_clearance(model: OrcFxAPI.Model) -> float:
    line = get_line(model=model)
    period = OrcFxAPI.PeriodNum.StaticState
    min_vertical_seabed_clearance = min(  # type: ignore
        line.RangeGraph(  # type: ignore
            varName='Vertical Seabed Clearance',
            period=period,
        ).Mean  # type: ignore
    )

    return cast(
        float,
        min_vertical_seabed_clearance
    )


################## UTILS ##################

def adjust_line_length(line: OrcFxAPI.OrcaFlexLineObject, new_length: float) -> None:
    current_line_length = line.CumulativeLength[-1]

    biggest_length_section_index = _get_section_with_biggest_length_index(
        line=line
    )

    current_biggest_section_length = line.Length[biggest_length_section_index]

    # If negative, payout means we are "collecting" (recolhendo, in pt-br) the line
    payout = new_length - current_line_length

    if current_biggest_section_length + payout < 0:
        # LLO: HEADS UP: if for some reason the biggest section length is negative,
        # we explicitly raise an error. This should be very rare, as I never experienced
        # a situation where I needed to reduce the line length so much that the biggest
        # section length became negative.
        # If we find this is actually a problem in practice, we should find a way to,
        # if the biggest section length is negative, reduce the length of the biggest section
        # to 0 and then reduce the length of the other sections proportionally
        # One must be careful with this tough, because this can mess up with the meshing
        # of the line. So, to implement it, we need to be able to delete/create/recreate
        # sections with the proper meshing.
        raise ValueError(
            f'''New length would make the biggest section length negative. 
            Current biggest section length: {current_biggest_section_length}. Payout: {payout}.'''
        )

    line.Length[biggest_length_section_index] = current_biggest_section_length + payout


def _get_section_with_biggest_length_index(line: OrcFxAPI.OrcaFlexLineObject) -> int:
    return list(line.Length).index(
        max(line.Length)
    )


################## CONVERGENCE ##################


# Constants

SECONDS_TO_FALLBACK_TO_QUICK = 5
'''After this time, the line StaticsStep1 will be set to "Quick"'''

SECONDS_TO_ABORT_QUICK = 140
'''After this time, the simulation will be aborted'''

X_AMOUNT_TO_MOVE_VCM_ON_QUICK = 50  # m
Z_AMOUNT_TO_MOVE_VCM_ON_QUICK = -50  # m
'''Amount to move the VCM on the X and Z axis when falling back to "Quick" statics.
This greatly diminishes the time to converge the statics'''


def try_to_calculate_statics_until_convergence(
    model: OrcFxAPI.Model,
) -> None:
    logger.debug('Trying to calculate statics until convergence...')

    line = get_line(model=model)

    try:
        logger.debug(
            f'''Calculating statics with "{line.StaticsStep1}" StaticsStep1 
                    (will fallback to "Quick" after {SECONDS_TO_FALLBACK_TO_QUICK}s if it does not converge)...''')
        model.staticsProgressHandler = _create_timeout_progress_handler(
            timeout=SECONDS_TO_FALLBACK_TO_QUICK
        )
        smart_calculate_statics(model=model)

    except Exception as exception:  # Simulation cancelled by model.staticsProgressHandler
        logger.debug(
            f'Could not converge after {SECONDS_TO_FALLBACK_TO_QUICK}s')
        logger.debug(exception)

        try:
            model.staticsProgressHandler = _create_timeout_progress_handler(
                timeout=SECONDS_TO_ABORT_QUICK
            )
            _fallback_to_quick_statics(model=model)

        except:  # Simulation cancelled by model.staticsProgressHandler
            logger.error(
                f'Could not converge after {SECONDS_TO_ABORT_QUICK}s')
            raise TimeoutError


STATIC_PROGRESS_HANDLER_RETURN = {
    'CANCEL_SIMULATION': True,  # This raises an exception
    'CONTINUE_SIMULATION': False,
}


def _create_timeout_progress_handler(
    timeout: int,  # seconds
):
    start_time = time.time()

    def _statics_progress_handler(
        model: OrcFxAPI.Model,
        progress: str
    ):
        '''

        --- Parameters ---
        model
            The model that is being simulated

        progress
            Example: Whole system statics:   38 (latest error = 3960.65 at VCM, RY)
        '''

        now = time.time()
        elapsed_time = now - start_time
        if elapsed_time > timeout:
            return STATIC_PROGRESS_HANDLER_RETURN['CANCEL_SIMULATION']

        return STATIC_PROGRESS_HANDLER_RETURN['CONTINUE_SIMULATION']

    return _statics_progress_handler


def _fallback_to_quick_statics(model: OrcFxAPI.Model):
    line = get_line(model=model)
    vcm = get_vcm(model=model)

    initial_z_to_move_vcm = -1*model.environment.WaterDepth + \
        Z_AMOUNT_TO_MOVE_VCM_ON_QUICK
    logger.debug(f'''Setting line StaticsStep1 to "Quick", moving the VCM > \\/ 
                        to ({X_AMOUNT_TO_MOVE_VCM_ON_QUICK}, {initial_z_to_move_vcm})m coordinates
                        and calculating statics
                        (will abort after {SECONDS_TO_ABORT_QUICK}s if it does not converge)...''')

    line.StaticsStep1 = 'Quick'
    vcm.InitialX = X_AMOUNT_TO_MOVE_VCM_ON_QUICK
    vcm.InitialZ = initial_z_to_move_vcm
    smart_calculate_statics(model=model)


def smart_calculate_statics(model: OrcFxAPI.Model):
    model.CalculateStatics()
    _use_specified_starting_shape(model=model)
    model.CalculateStatics()


def _use_specified_starting_shape(model: OrcFxAPI.Model):
    '''
    Equivalent to ALT+M+U keyboard shortcut on Orcaflex User Interface
    Menu -> Use Specified Starting Shape for lines (Static State)
    '''
    model.UseCalculatedPositions(
        SetLinesToUserSpecifiedStartingShape=True
    )


def get_vcm(model: OrcFxAPI.Model):
    return model['VCM']


LineType = Literal['AN', 'PO', 'UEH']

POSSIBLE_LINE_NAMES: List[LineType] = ['AN', 'PO', 'UEH']


def get_line(model: OrcFxAPI.Model) -> OrcFxAPI.OrcaFlexLineObject:
    for line_name in POSSIBLE_LINE_NAMES:
        try:
            return cast(
                OrcFxAPI.OrcaFlexLineObject,
                model[line_name]
            )

        except:
            continue

    raise ValueError(
        f"No valid line found in the model. We were assumming that you have a line named with one of these names: {POSSIBLE_LINE_NAMES}. If you didn't rename your line but still couldn't find its name on this list of names given, please ask to include the name of your line in the code."
    )


if __name__ == '__main__':
    base_model = OrcFxAPI.Model(
        filename=BASE_MODEL_ABS_PATH,
    )
    config_impact_on_length_rotation_curve_study(model=base_model)
