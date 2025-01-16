# External imports
import OrcFxAPI  # type: ignore
import time
import logging
from typing import (
    List,
    Union,
    Literal,
    cast,
)

# Internal imports
from .constants import (
    DEFAULT_VERTICALIZATION_TIMEOUT,
    MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
    MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
)
from .shared_types import (
    VerticalizationIteration,
    ConvergedVerticalizationIteration,
    NotConvergedVerticalizationIteration,
    SearchBounds,
    VerticalizationResult,
)

from ...shared_types import (
    AnalysisType,
    SeabedProfileType,
)
from .utils import (
    run_iteration,
    is_valid_iteration,
    needs_dredging,
    update_bounds,
    ensure_valid_length,
)
from ...utils import (
    adjust_model_to_case,
    get_length,
)


logger = logging.getLogger(__name__)


def verticalize(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
    max_vcm_rotation_2_angle: float,
    min_line_vertical_seabed_clearance: float,
    expected_VCM_A0: float,
    seabed_profile_type: SeabedProfileType,
    initial_length: Union[float, None] = None,
    timeout: float = DEFAULT_VERTICALIZATION_TIMEOUT,
) -> VerticalizationResult:
    adjust_model_to_case(
        model=model,
        target_case='static',
    )

    water_depth: float = model.environment.WaterDepth

    bounds: SearchBounds = {
        'min_length': MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH * water_depth,
        'max_length': MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH * water_depth,
        'min_angle': -max_vcm_rotation_2_angle,
        'max_angle': +max_vcm_rotation_2_angle,
        'min_clearance': min_line_vertical_seabed_clearance,
    }

    logger.info(
        f'Starting verticalization search with bounds:\n'
        f'  length [{bounds["min_length"]:.2f}, {bounds["max_length"]:.2f}] m,\n'
        f'  angle [{bounds["min_angle"]:.2f}, {bounds["max_angle"]:.2f}] deg,\n'
        f'  min clearance {bounds["min_clearance"]:.2f} m'
    )

    def _verticalize(
        initial_length: float,
        adjust_VCM_A0: bool,
        timeout: float,
    ):
        """This is just a closured function to avoid repeating the parameters."""
        return verticalize_for_phase(
            adjust_VCM_A0=adjust_VCM_A0,
            model=model,
            analysis_type=analysis_type,
            seabed_profile_type=seabed_profile_type,
            expected_VCM_A0=expected_VCM_A0,
            bounds=bounds,
            initial_length=initial_length,
            timeout=timeout,
        )

    first_phase = _verticalize(
        initial_length=initial_length or get_length(model=model),
        #
        # We expect that the first phase will be slower and we might get
        # very wrong results. If we adjusted the VCM A0, we might get a very
        # wrong solution. So, we only adjust the VCM A0 when
        # we are sure that we are close to the solution
        adjust_VCM_A0=False,
        timeout=timeout,
    )
    if first_phase['status'] != 'success':
        return first_phase

    logger.info(
        'First phase (without adjusting VCM A0) successful.\n'
        'Running second phase - now adjusting VCM A0.\n'
    )
    remaining_timeout = timeout - first_phase['seconds_to_run']

    second_phase = _verticalize(
        #
        # LLO: keep the initial length from the first phase
        initial_length=get_length(model=model),
        #
        adjust_VCM_A0=True,
        #
        # LLO: this should be fast, but lets give a bit more time to adjust VCM_A0
        # if we are here, it means that the first phase was successful and so
        # probably this is a valid solution
        # (it might be the case that, when adjusting the VCM A0, the solution
        # is not valid - we need to dredge, for instance. This is the whole point
        # why we are running the second phase)
        timeout=remaining_timeout + 20,
    )

    return {
        'status': second_phase['status'],
        'seconds_to_run': sum(
            [
                first_phase['seconds_to_run'],
                second_phase['seconds_to_run'],
            ]
        ),
        'iterations': [
            *first_phase['iterations'],
            *second_phase['iterations'],
        ],
    }


def verticalize_for_phase(
    adjust_VCM_A0: bool,
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
    seabed_profile_type: SeabedProfileType,
    expected_VCM_A0: float,
    bounds: SearchBounds,
    initial_length: float,
    timeout: float,
) -> VerticalizationResult:
    iterations: List[VerticalizationIteration] = []

    water_depth: float = model.environment.WaterDepth

    length = initial_length
    logger.info(
        f'Starting length ({length}m) corresponds to {length/water_depth:.0%} of water depth'
    )

    start_time = time.time()
    elapsed_seconds = 0

    while elapsed_seconds < timeout:
        iteration = run_iteration(
            model=model,
            length=length,
            analysis_type=analysis_type,
            seabed_profile_type=seabed_profile_type,
            expected_VCM_A0=expected_VCM_A0,
            adjust_VCM_A0=adjust_VCM_A0,
        )

        iterations.append(iteration)

        if needs_dredging(iteration=iteration, bounds=bounds):
            logger.info('Verticalization search indicates dredging is needed.')
            return {
                'status': 'needs_dredging',
                'seconds_to_run': time.time() - start_time,
                'iterations': iterations,
            }

        if is_valid_iteration(iteration=iteration, bounds=bounds):
            logger.info(
                f'Verticalization search converged at:\n'
                f'  length={length:.2f}m:\n'
                f'  angle={iteration["angle"]:.2f} deg,\n'
                f'  clearance={iteration["clearance"]:.2f}m'
            )
            return {
                'status': 'success',
                'seconds_to_run': time.time() - start_time,
                'iterations': iterations,
            }

        bounds = update_bounds(
            bounds=bounds,
            iterations=iterations,
        )
        length = _prepare_next_iteration(
            model=model,
            iterations=iterations,
            bounds=bounds,
        )

        elapsed_seconds = time.time() - start_time
        logger.info(f'Elapsed time: {elapsed_seconds:.2f}s')

    logger.info(
        f'Verticalization search did not converge after {timeout} seconds'
    )
    return {
        'status': 'timeout',
        'seconds_to_run': time.time() - start_time,
        'iterations': iterations,
    }


NextLength = float


def _prepare_next_iteration(
    model: OrcFxAPI.Model,
    iterations: List[VerticalizationIteration],
    bounds: SearchBounds,
) -> NextLength:
    last_iteration = iterations[-1]
    length = last_iteration['length']

    if not last_iteration['converged']:
        return _prepare_next_iteration_from_non_convergent(
            model=model,
            iterations=iterations,
            bounds=bounds,
        )

    else:
        last_iteration = cast(
            ConvergedVerticalizationIteration,
            last_iteration,
        )

        return _get_next_length(
            model=model,
            length=length,
            angle=last_iteration['angle'],
            bounds=bounds,
            direction=+1 if last_iteration['angle'] > 0 else -1,
            iterations=iterations,
        )


def _prepare_next_iteration_from_non_convergent(
    model: OrcFxAPI.Model,
    iterations: List[VerticalizationIteration],
    bounds: SearchBounds,
) -> NextLength:
    last_iteration = cast(
        NotConvergedVerticalizationIteration,
        iterations[-1],
    )
    length = last_iteration['length']
    tried_lengths = {iteration['length'] for iteration in iterations}

    def _valid_length(
        step: float,
        direction: Literal[-1, +1],
    ) -> NextLength:
        return ensure_valid_length(
            length=length,
            step=step,
            direction=direction,
            min_length=bounds['min_length'],
            max_length=bounds['max_length'],
            tried_lengths=tried_lengths,
        )

    converged_iterations = [
        cast(ConvergedVerticalizationIteration, it)
        for it in iterations
        if it['converged']
    ]

    if not converged_iterations:
        logger.debug('No converged iterations yet.')

        mid_length = (bounds['min_length'] + bounds['max_length']) / 2
        if mid_length not in tried_lengths:
            logger.debug(f'Trying mid length: {mid_length}')
            next_length = mid_length

        # If middle already tried, move a bit toward the bounds
        elif length < mid_length:
            logger.debug('Moving toward max length')
            next_length = length + (bounds['max_length'] - length) * 0.1

        else:
            logger.debug('Moving toward min length')
            next_length = length - (length - bounds['min_length']) * 0.1

    else:
        logger.debug('Found converged iterations.')
        last_converged_iteration = min(
            converged_iterations,
            key=lambda x: abs(x['length'] - length),
        )

        last_converged_angle = last_converged_iteration['angle']

        next_length = _get_next_length(
            model=model,
            length=length,
            angle=last_converged_angle,
            bounds=bounds,
            direction=+1 if last_converged_angle > 0 else -1,
            iterations=iterations,
        )

    return _valid_length(
        step=abs(next_length - length),
        direction=+1 if next_length > length else -1,
    )


VERY_HIGH_STATICS_TOLERANCE = 0.1
HIGH_STATICS_TOLERANCE = 0.001
INTERMEDIATE_STATICS_TOLERANCE = 1e-6
DEFAULT_STATICS_TOLEARANCE = 25e-6


def _get_next_length(
    model: OrcFxAPI.Model,
    length: float,
    angle: float,
    bounds: SearchBounds,
    direction: Literal[-1, +1],
    iterations: List[VerticalizationIteration],
) -> NextLength:
    def _valid_length(step: float) -> NextLength:
        return ensure_valid_length(
            length=length,
            step=step,
            direction=direction,
            min_length=bounds['min_length'],
            max_length=bounds['max_length'],
            tried_lengths={it['length'] for it in iterations},
        )

    if abs(angle) >= 60:
        model.general.StaticsTolerance = VERY_HIGH_STATICS_TOLERANCE
        return _valid_length(step=8)

    elif abs(angle) >= 30:
        model.general.StaticsTolerance = HIGH_STATICS_TOLERANCE
        return _valid_length(step=4)

    elif abs(angle) >= 10:
        model.general.StaticsTolerance = INTERMEDIATE_STATICS_TOLERANCE
        return _valid_length(step=2)

    elif abs(angle) >= 5:
        model.general.StaticsTolerance = DEFAULT_STATICS_TOLEARANCE
        return _valid_length(step=1)

    else:  # abs(angle) < 5
        model.general.StaticsTolerance = DEFAULT_STATICS_TOLEARANCE
        return _valid_length(step=0.1)
