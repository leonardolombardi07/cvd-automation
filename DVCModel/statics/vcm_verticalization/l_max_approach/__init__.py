# External imports
import OrcFxAPI  # type: ignore
import time
import logging
from typing import (
    List,
    cast,
)

# Internal imports
from ..constants import (
    DEFAULT_VERTICALIZATION_TIMEOUT,
    MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
)
from ..shared_types import (
    VerticalizationIteration,
    ConvergedVerticalizationIteration,
    SearchBounds,
    VerticalizationResult,
)

from ....shared_types import (
    AnalysisType,
    SeabedProfileType,
)
from ..utils import (
    run_iteration,
    is_valid_iteration,
    needs_dredging,
)
from ....utils import (
    adjust_model_to_case,
)


logger = logging.getLogger(__name__)


def verticalize(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
    max_vcm_rotation_2_angle: float,
    min_line_vertical_seabed_clearance: float,
    expected_VCM_A0: float,
    seabed_profile_type: SeabedProfileType,
    timeout: int = DEFAULT_VERTICALIZATION_TIMEOUT,
) -> VerticalizationResult:
    return _bounded_verticalization(
        model=model,
        analysis_type=analysis_type,
        max_vcm_rotation_2_angle=max_vcm_rotation_2_angle,
        min_line_vertical_seabed_clearance=min_line_vertical_seabed_clearance,
        expected_VCM_A0=expected_VCM_A0,
        seabed_profile_type=seabed_profile_type,
        maximum_length=_find_maximum_length(),
        timeout=timeout,
    )


def _bounded_verticalization(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
    max_vcm_rotation_2_angle: float,
    min_line_vertical_seabed_clearance: float,
    expected_VCM_A0: float,
    seabed_profile_type: SeabedProfileType,
    maximum_length: float,
    timeout: int = DEFAULT_VERTICALIZATION_TIMEOUT,
) -> VerticalizationResult:
    adjust_model_to_case(
        model=model,
        target_case='static',
    )

    water_depth: float = model.environment.WaterDepth

    bounds: SearchBounds = {
        'min_length': MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH * water_depth,
        'max_length': maximum_length,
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
    iterations: List[VerticalizationIteration] = []

    length = maximum_length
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
            adjust_VCM_A0=False,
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
                f'Initial Verticalization search converged at length {length:.2f}m: '
                f'angle={iteration["angle"]:.2f} deg, clearance={iteration["clearance"]:.2f}m'
            )

            # adjusted_VCM_A0_iterations = adjusted_VCM_A0_verticalization(
            #     model=model,
            #     initial_length=length,
            #     analysis_type=analysis_type,
            #     seabed_profile_type=seabed_profile_type,
            #     expected_VCM_A0=expected_VCM_A0,
            #     bounds=bounds,
            # )
            # iterations.extend(adjusted_VCM_A0_iterations)

            return {
                'status': 'success',
                'seconds_to_run': time.time() - start_time,
                'iterations': iterations,
            }

        last_iteration = iterations[-1]

        some_positive_angle = any(
            cast(ConvergedVerticalizationIteration, iteration)['angle'] > 0
            for iteration in iterations
            if iteration['converged']
        )

        if some_positive_angle:
            raise ValueError(
                'Last converged iteration had a positive angle, which should not happen'
            )

        if not last_iteration['converged']:
            length -= 0.1

        else:
            last_iteration = cast(
                ConvergedVerticalizationIteration,
                last_iteration,
            )
            angle = last_iteration['angle']
            if angle < -10:
                length -= 2
            elif angle < -5:
                length -= 1
            else:
                length -= 0.1

        elapsed_seconds = time.time() - start_time
        logger.info(f'Elapsed time: {elapsed_seconds:.2f}s')

    logger.info(
        f'Verticalization search did not converge after {DEFAULT_VERTICALIZATION_TIMEOUT} seconds'
    )
    return {
        'status': 'timeout',
        'seconds_to_run': time.time() - start_time,
        'iterations': iterations,
    }


def _find_maximum_length() -> float:
    return 875.0
