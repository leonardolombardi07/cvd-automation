# External imports
import OrcFxAPI  # type: ignore
from typing import (
    TypedDict,
    List,
    cast,
    Union,
    Literal,
)
from enum import Enum
import logging
import time

# Internal imports
from ....shared_types import (
    AnalysisType,
    SeabedProfileType,
)
from ....utils import (
    adjust_length,
    adjust_seabed,
    adjust_VCM_A0,
)
from ....results import (
    get_line_min_vertical_seabed_clearance,
    get_vcm_rotation_2,
)
from ...convergence import (
    try_to_calculate_statics_until_convergence,
    smart_calculate_statics,
)


# Constants

MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH = 0.85
"""We assume that the length corresponding to the minimum allowed distance 
to seabed is at least this percentage of the water depth.
26/08/2024: A study with a sample of 250 CVDs showed that the minimum length
was 89% of the water depth.
"""

OPTIMAL_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH = 0.96
"""This is our best initial guess.
26/08/2024: A study with a sample of 250 CVDs showed that the average length
was 96% of the water depth. 

We give a little margin because starting with a bigger length 
will make it faster to identify CVDs that need dredging.
"""

MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH = 1.0
"""We assume that the length corresponding to the minimum allowed distance
to seabed is at most this percentage of the water depth.
26/08/2024: A study with a sample of 250 CVDs showed that the maximum length
was 98% of the water depth.
"""

MIN_LENGTH_ADJUSTMENT = 0.1  # m
"""From experience, adjustments to the length lower than this might not have
a significant effect on the results."""

MAX_ITERATIONS = 100
"""Maximum number of iterations to run before giving up."""


logger = logging.getLogger(name=__name__)


class SearchDirection(Enum):
    """Enum for tracking search direction during length adjustments"""

    INCREASING = 1
    DECREASING = -1


class SearchBounds(TypedDict):
    """Type definition for search bounds parameters"""

    min_length: float  # Minimum allowed line length
    max_length: float  # Maximum allowed line length
    min_angle: float  # Minimum allowed VCM angle
    max_angle: float  # Maximum allowed VCM angle
    min_clearance: float  # Minimum required seabed clearance


class ConvergedIterationResult(TypedDict):
    """Type definition for a converged iteration result"""

    converged: Literal[True]
    length: float
    angle: float
    clearance: float
    seconds_to_run: float


class NotConvergedIterationResult(TypedDict):
    """Type definition for a non-converged iteration result"""

    converged: Literal[False]
    length: float
    clearance: None
    angle: None
    seconds_to_run: float


IterationResult = Union[
    ConvergedIterationResult,
    NotConvergedIterationResult,
]

VerticalizationResultStatus = Literal[
    'success',
    'needs_dredging',
    'max_iterations_reached',
    'unknown_error',
]

ALL_VERTICALIZATION_RESULT_STATUS: List[VerticalizationResultStatus] = [
    'success',
    'needs_dredging',
    'max_iterations_reached',
    'unknown_error',
]


class VerticalizationResult(TypedDict):
    """Type definition for the complete verticalization result"""

    status: VerticalizationResultStatus
    iterations: List[IterationResult]


class FineTuneResult(TypedDict):
    """Type definition for fine-tuning results"""

    iterations: List[IterationResult]


def calculate_statics_until_vcm_verticalization(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
    max_vcm_rotation_2_angle: float,
    min_line_vertical_seabed_clearance: float,
    expected_VCM_A0: float,
    seabed_profile_type: SeabedProfileType,
) -> VerticalizationResult:
    """
    Main function to find a valid line length for VCM verticalization.
    """

    # Initialize search bounds
    water_depth = cast(float, model.environment.WaterDepth)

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

    iterations: List[IterationResult] = []
    current_length = OPTIMAL_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH * water_depth
    current_direction = SearchDirection.DECREASING

    logger.info(
        f'Starting length corresponds to {OPTIMAL_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH:.0%} of water depth'
    )

    while len(iterations) < MAX_ITERATIONS:
        result = _run_iteration(
            model=model,
            analysis_type=analysis_type,
            seabed_profile_type=seabed_profile_type,
            length=current_length,
        )
        iterations.append(result)

        if _needs_dredging(result=result, bounds=bounds):
            logger.info('Verticalization search indicates dredging is needed.')
            return {
                'status': 'needs_dredging',
                'iterations': iterations,
            }

        if _is_valid_result(result=result, bounds=bounds):
            logger.info(
                f'Verticalization search converged at length {current_length:.2f}m: '
                f'angle={result["angle"]:.2f} deg, clearance={result["clearance"]:.2f}m'
            )
            fine_tune_result = _fine_tune_solution(
                model=model,
                analysis_type=analysis_type,
                seabed_profile_type=seabed_profile_type,
                expected_VCM_A0=expected_VCM_A0,
                initial_result=result,
                bounds=bounds,
            )
            iterations.extend(fine_tune_result['iterations'])

            return {
                'status': 'success',
                'iterations': iterations,
            }

        logger.debug('Iteration is not valid.')

        if result['converged']:
            # Update direction based on VCM angle

            result = cast(ConvergedIterationResult, result)

            if result['angle'] > bounds['max_angle']:
                new_direction = SearchDirection.INCREASING

            elif result['angle'] < bounds['min_angle']:
                new_direction = SearchDirection.DECREASING

            else:
                # If angle is within bounds, maintain current direction
                new_direction = current_direction

            if new_direction != current_direction:
                logger.info(
                    f'Changing direction from {current_direction.name} to {new_direction.name} '
                    f'based on VCM angle {result["angle"]:.2f}'
                )
                current_direction = new_direction

        # Get prev_result converged iteration if available
        prev_result = next(
            (it for it in reversed(iterations[:-1]) if it['converged']),
            None,
        )

        # Determine next length to try
        if (prev_result and prev_result['converged']) and result['converged']:
            prev_result = cast(ConvergedIterationResult, prev_result)
            result = cast(ConvergedIterationResult, result)

            if (
                prev_result['angle'] * result['angle'] < 0
            ):  # Sign change detected
                # Switch to bisection-like approach
                new_length = (prev_result['length'] + result['length']) / 2

                if abs(new_length - current_length) < MIN_LENGTH_ADJUSTMENT:
                    # If adjustment would be too small, make minimum adjustment
                    new_length = (
                        current_length
                        + current_direction.value * MIN_LENGTH_ADJUSTMENT
                    )

            else:
                new_length = _estimate_next_length(
                    current=result,
                    prev=prev_result,
                    direction=current_direction,
                    bounds=bounds,
                )

        else:
            new_length = _estimate_next_length(
                current=result,
                prev=prev_result,
                direction=current_direction,
                bounds=bounds,
            )

        # Ensure we stay within bounds
        current_length = max(
            bounds['min_length'],
            min(new_length, bounds['max_length']),
        )

    logger.debug(f'Maximum number of iterations reached ({MAX_ITERATIONS})')
    return {
        'status': 'max_iterations_reached',
        'iterations': iterations,
    }


def _is_valid_result(
    result: IterationResult,
    bounds: SearchBounds,
) -> bool:
    """
    Check if an result result meets all constraints.
    """

    if not result['converged']:
        return False

    result = cast(ConvergedIterationResult, result)

    return (
        bounds['min_angle'] <= result['angle'] <= bounds['max_angle']
        and result['clearance'] >= bounds['min_clearance']
    )


def _needs_dredging(
    result: IterationResult,
    bounds: SearchBounds,
) -> bool:
    """
    Check if the current state indicates dredging is needed.
    """

    if not result['converged']:
        return False

    result = cast(ConvergedIterationResult, result)

    return (
        result['angle'] > bounds['max_angle']
        and result['clearance'] < bounds['min_clearance']
    )


def _estimate_next_length(
    current: IterationResult,
    prev: Union[IterationResult, None],
    direction: SearchDirection,
    bounds: SearchBounds,
) -> float:
    """
    Estimate the next length to try based on current and prev results.
    """

    # Check for consecutive negative seabed clearances
    if (
        prev
        and prev['converged']
        and current['converged']
        and prev['clearance'] is not None
        and current['clearance'] is not None
        and prev['clearance'] < 0
        and current['clearance'] < 0
    ):
        # Increase adjustment but maintain decreasing direction
        return current['length'] - 5

    if not current['converged'] or current['angle'] is None:
        # If current iteration didn't converge, make a conservative adjustment
        return current['length'] + direction.value * MIN_LENGTH_ADJUSTMENT

    if prev is None or not prev['converged'] or prev['angle'] is None:
        # Without valid prev result, use basic adjustment
        adjustment = MIN_LENGTH_ADJUSTMENT
        if abs(current['angle']) > 2.0:
            adjustment = MIN_LENGTH_ADJUSTMENT * 2
        return current['length'] + direction.value * adjustment

    # Calculate rate of angle change with respect to length
    angle_derivative = (current['angle'] - prev['angle']) / (
        current['length'] - prev['length']
    )

    if abs(angle_derivative) < 1e-6:
        # If angle barely changing, make larger adjustment
        return current['length'] + direction.value * MIN_LENGTH_ADJUSTMENT * 2

    # Target middle of acceptable angle range
    target_angle = (bounds['max_angle'] + bounds['min_angle']) / 2
    # Estimate length change needed using linear approximation
    length_change = (target_angle - current['angle']) / angle_derivative

    # Limit the adjustment to reasonable bounds
    max_adjustment = MIN_LENGTH_ADJUSTMENT * 5
    length_change = max(
        min(length_change, max_adjustment),
        -max_adjustment,
    )

    # Always apply the direction to maintain consistent search direction
    if length_change > 0 and direction == SearchDirection.DECREASING:
        length_change = -length_change

    elif length_change < 0 and direction == SearchDirection.INCREASING:
        length_change = -length_change

    return current['length'] + length_change


def _run_iteration(
    model: OrcFxAPI.Model,
    seabed_profile_type: SeabedProfileType,
    analysis_type: AnalysisType,
    length: float,
) -> IterationResult:
    """
    Execute a single iteration with the given length.
    """

    start = time.time()

    try:
        logger.info(f'Running iteration with length {length}m')

        adjust_length(model=model, new_length=length)
        _try_to_calculate_statics_until_convergence_and_adjust_seabed(
            model=model,
            seabed_profile_type=seabed_profile_type,
        )

        clearance = get_line_min_vertical_seabed_clearance(
            model=model,
            analysis_type=analysis_type,
        )

        angle = get_vcm_rotation_2(model=model)

        iteration: ConvergedIterationResult = {
            'converged': True,
            'length': length,
            'angle': angle,
            'clearance': clearance,
            'seconds_to_run': time.time() - start,
        }
        logger.info(
            f'Iteration converged at length {length}m: angle={angle:.2f} deg, clearance={clearance:.2f}m'
        )

        return iteration

    except Exception as e:
        logger.error(f'Iteration failed at length {length}m: {str(e)}')
        return {
            'converged': False,
            'length': length,
            'angle': None,
            'clearance': None,
            'seconds_to_run': time.time() - start,
        }


def _fine_tune_solution(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
    expected_VCM_A0: float,
    seabed_profile_type: SeabedProfileType,
    initial_result: IterationResult,
    bounds: SearchBounds,
    max_fine_tune_iterations: int = 5,
) -> FineTuneResult:
    """
    Fine-tune a valid solution to make sure the solution is valid while maintaining constraints.

    # TODO: not sure if "fine tune" is the best naming here
    """

    iterations: List[IterationResult] = []
    adjusted = adjust_VCM_A0(
        model=model,
        expected_VCM_A0=expected_VCM_A0,
    )
    result = _run_iteration(
        model=model,
        analysis_type=analysis_type,
        seabed_profile_type=seabed_profile_type,
        length=adjusted['new_length'],
    )
    iterations.append(result)

    return {
        'iterations': iterations,
    }


def _try_to_calculate_statics_until_convergence_and_adjust_seabed(
    model: OrcFxAPI.Model,
    seabed_profile_type: SeabedProfileType,
) -> None:
    try_to_calculate_statics_until_convergence(
        model=model,
    )
    adjust_seabed(
        model=model,
        seabed_profile_type=seabed_profile_type,
    )
    smart_calculate_statics(
        model=model,
    )
