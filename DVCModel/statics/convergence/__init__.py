# External imports
import OrcFxAPI  # type: ignore
import time
import logging


# Internal imports
from ...utils import (
    get_line,
    get_vcm,
    get_model_used_buoys,
)


logger = logging.getLogger(name=__name__)


DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK = 10
DEFAULT_SECONDS_TO_ABORT_QUICK = 140
DEFAULT_X_TO_MOVE_VCM_ON_QUICK = 200  # meters
DEFAULT_Z_BELOW_SEABED_AMOUNT_TO_MOVE_VCM_ON_QUICK = -200  # meters


def try_to_calculate_statics_until_convergence(
    model: OrcFxAPI.Model,
    seconds_to_fallback_to_quick: int = DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK,
    seconds_to_abort_quick: int = DEFAULT_SECONDS_TO_ABORT_QUICK,
    x_to_move_vcm_on_quick: int = DEFAULT_X_TO_MOVE_VCM_ON_QUICK,
    z_below_seabed_amount_to_move_vcm_on_quick: int = DEFAULT_Z_BELOW_SEABED_AMOUNT_TO_MOVE_VCM_ON_QUICK,
) -> None:
    """Calculates statics until convergence, falling back to "Quick" and isolating the
    VCM if it does not converge.
    Default parameters are based on experience and should be adjusted if necessary.

    --- Parameters ---
    model
        The model that is being simulated

    seconds_to_fallback_to_quick
        After this time, the line StaticsStep1 will be set to "Quick"

    seconds_to_abort_quick
        After this time, the simulation will be aborted if it does not converge

    x_to_move_vcm_on_quick
        Amount to move the VCM on the X axis when falling back to "Quick" statics

    z_below_seabed_amount_to_move_vcm_on_quick
        Amount to move the VCM below the seabed when falling back to "Quick" statics
    """

    logger.debug('Trying to calculate statics until convergence...')

    line = get_line(model=model)

    logger.debug(
        'Moving 3D buoys up (if any) to avoid slack links and improve convergence...'
    )
    _avoid_slack_buoy_links(
        model=model,
        meters_to_move_up=1,
    )

    try:
        logger.info(
            f"""Calculating statics with "{line.StaticsStep1}" StaticsStep1 
                    (will fallback to "Quick" after {seconds_to_fallback_to_quick}s if it does not converge)..."""
        )
        model.staticsProgressHandler = _create_timeout_progress_handler(
            timeout=seconds_to_fallback_to_quick,
        )
        smart_calculate_statics(model=model)

    except (
        Exception
    ) as exception:  # Simulation cancelled by model.staticsProgressHandler
        logger.info(f'Could not converge after {seconds_to_fallback_to_quick}s')
        logger.debug(exception)

        try:
            logger.info(f"""Setting line StaticsStep1 to "Quick", moving the VCM > \\/ 
                        to ({x_to_move_vcm_on_quick}, {z_below_seabed_amount_to_move_vcm_on_quick} below seabed)m coordinates
                        and calculating statics
                        (will abort after {seconds_to_abort_quick}s if it does not converge)...""")

            model.staticsProgressHandler = _create_timeout_progress_handler(
                timeout=seconds_to_abort_quick,
            )

            _fallback_to_quick_statics(
                model=model,
                x_to_move_vcm_on_quick=x_to_move_vcm_on_quick,
                z_below_seabed_amount_to_move_vcm_on_quick=z_below_seabed_amount_to_move_vcm_on_quick,
            )

        except (
            Exception
        ):  # Simulation cancelled by model.staticsProgressHandler
            logger.error(f'Could not converge after {seconds_to_abort_quick}s')
            raise TimeoutError


def _avoid_slack_buoy_links(
    model: OrcFxAPI.Model,
    meters_to_move_up: float = 1,
) -> None:
    """
    LLO: this was an advice from Orcina support.

    The idea is to avoid Singular Jacobian errors (if we were using Orcaflex 11.4+,
    we could twek the "Jacobian perturbation factor" instead).

    As the line/humpback length reduces through iterations, the “link” objects connecting the
    line to the two 3D buoys become slack - and slack lines or links are known to occasionally
    cause singular Jacobian errors as they have an infinite number of static solutions.

    One way to fix this is to make sure that the links are under tension in the reset state -
    to do this, we can move the two 3D buoys vertically up from the position they had adopted
    in the previous iteration by X meters before solving statics.
    """

    buoys = get_model_used_buoys(model=model)
    for buoy in buoys:
        buoy['buoy_3D_object'].InitialZ += meters_to_move_up


def _create_timeout_progress_handler(
    timeout: int,  # seconds
):
    CANCEL_SIMULATION = True  # This raises an exception
    CONTINUE_SIMULATION = False

    start_time = time.time()

    def _statics_progress_handler(
        model: OrcFxAPI.Model,
        progress: str,
    ):
        """

        --- Parameters ---
        model
            The model that is being simulated

        progress
            Example: Whole system statics:   38 (latest error = 3960.65 at VCM, RY)
        """

        now = time.time()
        elapsed_time = now - start_time
        if elapsed_time > timeout:
            return CANCEL_SIMULATION
        else:
            return CONTINUE_SIMULATION

    return _statics_progress_handler


def _fallback_to_quick_statics(
    model: OrcFxAPI.Model,
    x_to_move_vcm_on_quick: int,
    z_below_seabed_amount_to_move_vcm_on_quick: int,
):
    line = get_line(model=model)
    vcm = get_vcm(model=model)

    z_to_move_vcm = (
        -1 * model.environment.WaterDepth
        + z_below_seabed_amount_to_move_vcm_on_quick
    )

    line.StaticsStep1 = 'Quick'
    vcm.InitialX = x_to_move_vcm_on_quick
    vcm.InitialZ = z_to_move_vcm
    smart_calculate_statics(model=model)


def smart_calculate_statics(model: OrcFxAPI.Model):
    logger.debug('Calculating statics and using specified starting shape...')
    model.CalculateStatics()
    _use_specified_starting_shape(model=model)
    model.CalculateStatics()


def _use_specified_starting_shape(model: OrcFxAPI.Model):
    """
    Equivalent to ALT+M+U keyboard shortcut on Orcaflex User Interface
    Menu -> Use Specified Starting Shape for lines (Static State)
    """
    model.UseCalculatedPositions(SetLinesToUserSpecifiedStartingShape=True)
