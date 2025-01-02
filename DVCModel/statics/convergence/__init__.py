# External imports
import OrcFxAPI  # type: ignore
import time
import logging


# Internal imports
from ...utils import get_line, get_vcm

# Constants

SECONDS_TO_FALLBACK_TO_QUICK = 5
'''After this time, the line StaticsStep1 will be set to "Quick"'''

SECONDS_TO_ABORT_QUICK = 140
'''After this time, the simulation will be aborted'''

X_TO_MOVE_VCM_ON_QUICK_STATICS = 50  # m
Z_AMOUNT_TO_MOVE_VCM_ON_QUICK_STATICS = -50  # m
'''Amount to move the VCM on the X and Z axis when falling back to "Quick" statics.
This greatly diminishes the time to converge the statics'''


logger = logging.getLogger(name=__name__)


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

    z_to_move_vcm = -1*model.environment.WaterDepth + \
        Z_AMOUNT_TO_MOVE_VCM_ON_QUICK_STATICS
    logger.debug(f'''Setting line StaticsStep1 to "Quick", moving the VCM > \\/ 
                        to ({X_TO_MOVE_VCM_ON_QUICK_STATICS}, {z_to_move_vcm})m coordinates
                        and calculating statics
                        (will abort after {SECONDS_TO_ABORT_QUICK}s if it does not converge)...''')

    line.StaticsStep1 = 'Quick'
    vcm.InitialX = X_TO_MOVE_VCM_ON_QUICK_STATICS
    vcm.InitialZ = z_to_move_vcm
    smart_calculate_statics(model=model)


def smart_calculate_statics(model: OrcFxAPI.Model):
    logger.debug('Calculating statics and using specified starting shape...')
    model.CalculateStatics()
    _use_specified_starting_shape(model=model)
    model.CalculateStatics()


def get_vcm(model: OrcFxAPI.Model):
    return model['VCM']


def _use_specified_starting_shape(model: OrcFxAPI.Model):
    '''
    Equivalent to ALT+M+U keyboard shortcut on Orcaflex User Interface
    Menu -> Use Specified Starting Shape for lines (Static State)
    '''
    model.UseCalculatedPositions(
        SetLinesToUserSpecifiedStartingShape=True
    )
