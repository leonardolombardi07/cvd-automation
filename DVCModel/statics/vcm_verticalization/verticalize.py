# External imports
import OrcFxAPI  # type: ignore
import time
import logging
from typing import (
    List,
    Union,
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
        f'Starting verticalization search with bounds: '
        f'length [{bounds["min_length"]:.2f}, {bounds["max_length"]:.2f}] m, '
        f'angle [{bounds["min_angle"]:.2f}, {bounds["max_angle"]:.2f}] deg, '
        f'min clearance {bounds["min_clearance"]:.2f} m'
    )

    def _verticalize(
        adjust_VCM_A0: bool,
        initial_length: float,
        timeout: float,
    ):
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
        'First phase (without adjusting VCM A0) successful.'
        'Running second phase, adjusting VCM A0.'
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
                f'Verticalization search converged at length {length:.2f}m: '
                f'angle={iteration["angle"]:.2f} deg, '
                f'clearance={iteration["clearance"]:.2f}m'
            )
            return {
                'status': 'success',
                'seconds_to_run': time.time() - start_time,
                'iterations': iterations,
            }

        length = _prepare_next_iteration(
            model=model,
            iterations=iterations,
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


VERY_HIGH_STATICS_TOLERANCE = 0.1
HIGH_STATICS_TOLERANCE = 0.001
INTERMEDIATE_STATICS_TOLERANCE = 1e-6
DEFAULT_STATICS_TOLEARANCE = 25e-6

NextLength = float


def _prepare_next_iteration(
    model: OrcFxAPI.Model,
    iterations: List[VerticalizationIteration],
) -> NextLength:
    last_iteration = iterations[-1]
    length = last_iteration['length']

    if not last_iteration['converged']:
        # TODO: define smarter algorithm
        return length - 1

    else:
        last_iteration = cast(
            ConvergedVerticalizationIteration,
            last_iteration,
        )

        angle = last_iteration['angle']
        direction = +1 if angle > 0 else -1

        if abs(angle) >= 60:
            model.general.StaticsTolerance = VERY_HIGH_STATICS_TOLERANCE
            return length + direction * 8

        elif abs(angle) >= 30:
            model.general.StaticsTolerance = HIGH_STATICS_TOLERANCE
            return length + direction * 4

        elif abs(angle) >= 10:
            model.general.StaticsTolerance = INTERMEDIATE_STATICS_TOLERANCE
            return length + direction * 2

        elif abs(angle) >= 5:
            model.general.StaticsTolerance = DEFAULT_STATICS_TOLEARANCE
            return length + direction * 1

        else:  # abs(angle) < 5
            model.general.StaticsTolerance = DEFAULT_STATICS_TOLEARANCE
            return length + direction * 0.1
