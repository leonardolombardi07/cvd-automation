# External imports
import OrcFxAPI  # type: ignore
import logging
from typing import List, Dict, Union, Callable
from typing_extensions import TypedDict, NotRequired

# Internal imports
from ..utils import adjust_model_to_case


class StrictDynamicHeaveUpOptions(TypedDict):
    percentages_to_validate_simulation: List[Union[float, int]]
    tolerance_for_time_to_validate_simulation: float
    abort_simulation_on_invalid_model: bool
    seconds_to_stabilize_flange_loads: Union[float, int]


DEFAULT_DYNAMIC_HEAVE_UP_OPTIONS: StrictDynamicHeaveUpOptions = {
    'percentages_to_validate_simulation': [5, 10, 15, 25, 40, 80],
    'tolerance_for_time_to_validate_simulation': 2,
    'abort_simulation_on_invalid_model': True,
    'seconds_to_stabilize_flange_loads': 30,
}


class DynamicHeaveUpOptions(TypedDict, total=False):
    percentages_to_validate_simulation: NotRequired[List[Union[float, int]]]
    tolerance_for_time_to_validate_simulation: NotRequired[float]
    abort_simulation_on_invalid_model: NotRequired[bool]
    seconds_to_stabilize_flange_loads: NotRequired[Union[float, int]]


logger = logging.getLogger(__name__)


ValidateModel = Callable[
    ...,  # Parameters
    bool,  # Return type
]


def run_dynamic_heave_up_simulation(
    model: OrcFxAPI.Model,
    validate_model: ValidateModel,
    options: DynamicHeaveUpOptions = {},
):
    # uppercase to grab attention
    logger.info('RUNNING DYNAMIC HEAVE-UP SIMULATION...')

    merged_options: StrictDynamicHeaveUpOptions = {
        **DEFAULT_DYNAMIC_HEAVE_UP_OPTIONS,
        **options,
    }

    adjust_model_to_case(
        model=model,
        target_case='dynamic_heave_up',
    )
    model.general.StageDuration[2] = merged_options[
        'seconds_to_stabilize_flange_loads'
    ]

    simulation_flow_handler = _create_simulation_flow_handler(
        model=model,
        validate_model=validate_model,
        options=merged_options,
    )

    return simulation_flow_handler()


DYNAMIC_PROGRESS_HANDLER_RETURN = {
    'CANCEL_SIMULATION': True,  # This raise an exception
    'CONTINUE_SIMULATION': False,
}


def _create_simulation_flow_handler(
    model: OrcFxAPI.Model,
    validate_model: ValidateModel,
    options: StrictDynamicHeaveUpOptions,
):
    validated_times: Dict[
        float,  # time
        bool,  # has been validated?
    ] = {}

    def _dynamics_progress_handler(
        model: OrcFxAPI.Model,
        time: float,
        start: float,
        stop: float,
    ):
        """
        Periodically pause the simulation and validate the results.
        We don't need to run the entire simulation if we know that the results are not valid.

        time is the current simulation time.
        start is the simulation start time.
        stop is the simulation stop time (when it finishes).
        """

        total_sim_time = stop - start

        if not _is_time_to_validate_simulation(
            time=time,
            times_to_validate_simulation=[
                total_sim_time * percentage / 100
                for percentage in options['percentages_to_validate_simulation']
            ],
            tolerance=options['tolerance_for_time_to_validate_simulation']
            / 100,
            validated_times=validated_times,
        ):
            return DYNAMIC_PROGRESS_HANDLER_RETURN['CONTINUE_SIMULATION']

        model.PauseSimulation()
        # model.PauseSimulation() is handling control to _simulation_flow_handler
        # Nothing below this line is executed here

    def _simulation_flow_handler() -> None:
        try:
            logger.debug(f'Running simulation from {str(model.state)} state')
            model.RunSimulation()

        except Exception as exception:
            # We are not expecting this to happen, but just to highlight
            # that dynamic_progress_handler can raise an error
            logger.error(
                'Simulation might be cancelled by model.dynamicsProgressHandler'
            )

            # Maybe there was some error in the model, so we need to log this as well
            logger.error(exception)
            pass

        # When the simulation is paused (by dynamicsProgressHanlder)
        # or completed, we execute the code below

        simulation = model.simulationTimeStatus
        paused_or_completed = (
            'completed' if model.simulationComplete else 'paused'
        )
        logger.debug(
            f'Simulation {paused_or_completed} at {round(simulation.CurrentTime, 2)}s'
        )

        if model.simulationComplete:
            return

        # Code below means simulation was paused by dynamicsProgressHandler

        is_valid_model = validate_model()
        if options['abort_simulation_on_invalid_model'] and not is_valid_model:
            logger.error(
                'Model is invalid. Aborting simulation (as specified in options).'
            )
            return

        # Resume simulation
        valid_or_invalid = 'valid' if is_valid_model else 'invalid'
        logger.debug(f'Model is {valid_or_invalid}. Resuming simulation...')
        return _simulation_flow_handler()

    model.dynamicsProgressHandler = _dynamics_progress_handler
    return _simulation_flow_handler


def _is_time_to_validate_simulation(
    time: float,
    tolerance: float,
    times_to_validate_simulation: List[float],
    validated_times: Dict[float, bool],
) -> bool:
    for validation_time in times_to_validate_simulation:
        is_in_tolerance_window = abs(time - validation_time) <= tolerance
        has_been_validated_before = validated_times.get(validation_time, False)

        if is_in_tolerance_window and not has_been_validated_before:
            validated_times[validation_time] = True
            return True

    return False
