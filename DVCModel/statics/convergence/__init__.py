# External imports
import OrcFxAPI  # type: ignore
import time
import logging


# Internal imports
from ...utils import get_line, get_vcm


logger = logging.getLogger(name=__name__)


def try_to_calculate_statics_until_convergence(
    model: OrcFxAPI.Model,
    seconds_to_fallback_to_quick: int = 5,
    seconds_to_abort_quick: int = 140,
    x_to_move_vcm_on_quick_statics: int = 50,
    z_below_seabed_amount_to_move_vcm_on_quick_statics: int = -50,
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

    x_to_move_vcm_on_quick_statics
        Amount to move the VCM on the X axis when falling back to "Quick" statics

    z_below_seabed_amount_to_move_vcm_on_quick_statics
        Amount to move the VCM below the seabed when falling back to "Quick" statics
    """

    logger.debug('Trying to calculate statics until convergence...')

    line = get_line(model=model)

    try:
        logger.debug(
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
        logger.debug(
            f'Could not converge after {seconds_to_fallback_to_quick}s'
        )
        logger.debug(exception)

        try:
            logger.debug(f"""Setting line StaticsStep1 to "Quick", moving the VCM > \\/ 
                        to ({x_to_move_vcm_on_quick_statics}, {z_below_seabed_amount_to_move_vcm_on_quick_statics} below seabed)m coordinates
                        and calculating statics
                        (will abort after {seconds_to_abort_quick}s if it does not converge)...""")

            model.staticsProgressHandler = _create_timeout_progress_handler(
                timeout=seconds_to_abort_quick,
            )

            _fallback_to_quick_statics(
                model=model,
                x_to_move_vcm_on_quick_statics=x_to_move_vcm_on_quick_statics,
                z_below_seabed_amount_to_move_vcm_on_quick_statics=z_below_seabed_amount_to_move_vcm_on_quick_statics,
            )

        except (
            Exception
        ):  # Simulation cancelled by model.staticsProgressHandler
            logger.error(f'Could not converge after {seconds_to_abort_quick}s')
            raise TimeoutError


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
    x_to_move_vcm_on_quick_statics: int,
    z_below_seabed_amount_to_move_vcm_on_quick_statics: int,
):
    line = get_line(model=model)
    vcm = get_vcm(model=model)

    z_to_move_vcm = (
        -1 * model.environment.WaterDepth
        + z_below_seabed_amount_to_move_vcm_on_quick_statics
    )

    line.StaticsStep1 = 'Quick'
    vcm.InitialX = x_to_move_vcm_on_quick_statics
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
