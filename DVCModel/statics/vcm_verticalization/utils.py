# External imports
import OrcFxAPI  # type: ignore
import time
import logging
from typing import (
    cast,
)

# Internal imports
from .shared_types import (
    VerticalizationIteration,
    ConvergedVerticalizationIteration,
    SearchBounds,
)
from ...shared_types import (
    AnalysisType,
    SeabedProfileType,
)
from ...utils import (
    adjust_length,
    adjust_seabed,
    adjust_VCM_A0 as _adjust_VCM_A0,
)
from ...results import (
    get_line_min_vertical_seabed_clearance,
    get_vcm_rotation_2,
)
from ..convergence import (
    try_to_calculate_statics_until_convergence,
    smart_calculate_statics,
)


logger = logging.getLogger(__name__)


def needs_dredging(
    iteration: VerticalizationIteration,
    bounds: SearchBounds,
) -> bool:
    """
    Check if the current state indicates dredging is needed.
    """

    if not iteration['converged']:
        return False

    iteration = cast(ConvergedVerticalizationIteration, iteration)

    return (
        iteration['angle'] > bounds['max_angle']
        and iteration['clearance'] < bounds['min_clearance']
    )


def is_valid_iteration(
    iteration: VerticalizationIteration,
    bounds: SearchBounds,
) -> bool:
    """
    Check if an iteration iteration meets all constraints.
    """

    if not iteration['converged']:
        return False

    iteration = cast(ConvergedVerticalizationIteration, iteration)

    return (
        bounds['min_angle'] <= iteration['angle'] <= bounds['max_angle']
        and iteration['clearance'] >= bounds['min_clearance']
    )


def run_iteration(
    model: OrcFxAPI.Model,
    length: float,
    analysis_type: AnalysisType,
    seabed_profile_type: SeabedProfileType,
    expected_VCM_A0: float,
    adjust_VCM_A0: bool,
) -> VerticalizationIteration:
    """
    Execute a single iteration with the given length.
    """

    def _run_statics() -> None:
        try_to_calculate_statics_until_convergence(
            model=model,
        )

        if adjust_VCM_A0:
            _adjust_VCM_A0(
                model=model,
                expected_VCM_A0=expected_VCM_A0,
            )
            smart_calculate_statics(
                model=model,
            )

        adjust_seabed(
            model=model,
            seabed_profile_type=seabed_profile_type,
        )
        smart_calculate_statics(
            model=model,
        )

    start = time.time()

    try:
        logger.info('')
        logger.info(
            f'Running iteration with length {length}m, tolerance={model.general.StaticsTolerance}'
        )

        adjust_length(model=model, new_length=length)
        _run_statics()

        clearance = get_line_min_vertical_seabed_clearance(
            model=model,
            analysis_type=analysis_type,
        )

        angle = get_vcm_rotation_2(model=model)

        seconds_to_run = time.time() - start

        iteration: ConvergedVerticalizationIteration = {
            'converged': True,
            'length': length,
            'angle': angle,
            'clearance': clearance,
            'seconds_to_run': seconds_to_run,
        }
        logger.info(
            f'Iteration converged at length {length}m: angle={angle:.2f} deg, clearance={clearance:.2f}m, seconds_to_run={seconds_to_run:.2f}s',
        )

        return iteration

    except Exception as e:
        seconds_to_run = time.time() - start
        logger.error(
            f'Iteration failed at length {length}m: {str(e)}, seconds_to_run={seconds_to_run:.2f}s'
        )
        logger.error(e)
        return {
            'converged': False,
            'length': length,
            'angle': None,
            'clearance': None,
            'seconds_to_run': seconds_to_run,
        }
