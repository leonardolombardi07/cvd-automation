# External imports
import OrcFxAPI  # type: ignore
import time
import logging
import random
from typing import (
    cast,
    List,
    Set,
    Literal,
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


def update_bounds(
    bounds: SearchBounds,
    iterations: List[VerticalizationIteration],
) -> SearchBounds:
    bigger_than_max_angle_lengths = [
        it['length']
        for it in iterations
        if it['converged']
        and cast(ConvergedVerticalizationIteration, it)['angle']
        > bounds['max_angle']
    ]

    max_length_for_bigger_than_max_angle = max(
        bigger_than_max_angle_lengths,
        default=None,
    )
    if max_length_for_bigger_than_max_angle is not None:
        bounds['min_length'] = max(
            bounds['min_length'],
            max_length_for_bigger_than_max_angle,
        )

    smaller_than_min_angle_lengths = [
        it['length']
        for it in iterations
        if it['converged']
        and cast(ConvergedVerticalizationIteration, it)['angle']
        < bounds['min_angle']
    ]

    min_length_for_smaller_than_min_angle = min(
        smaller_than_min_angle_lengths,
        default=None,
    )
    if min_length_for_smaller_than_min_angle is not None:
        bounds['max_length'] = min(
            bounds['max_length'],
            min_length_for_smaller_than_min_angle,
        )

    return bounds


def ensure_valid_length(
    length: float,
    step: float,
    direction: Literal[-1, 1],
    min_length: float,
    max_length: float,
    tried_lengths: Set[float],
) -> float:
    """
    Ensure valid next length by checking that it is:
    1. Within bounds
    2. Not previously tried

    Searches in the specified direction, reducing the step size if needed
    until a valid length is found.
    """

    candidate_next_length = length + step * direction

    logger.debug(
        'Ensure valid length: \n'
        f'length={length}m, step={step}m, direction={direction}, \n'
        f'Candidate next length={candidate_next_length}, \n'
        f'min_length={min_length}, max_length={max_length}, \n'
        f'tried_lengths={tried_lengths}'
    )

    # First bound the length
    if candidate_next_length <= min_length:
        candidate_next_length = min_length
        logger.debug('Candidate next length is below min_length')

    elif candidate_next_length >= max_length:
        candidate_next_length = max_length
        logger.debug('Candidate next length is above max_length')

    if candidate_next_length not in tried_lengths:
        logger.debug('Candidate next length is not in tried_lengths')
        return candidate_next_length

    # Update directions if we hit the bounds
    logger.debug('Candidate next length is in tried_lengths')
    logger.debug(f'May update direction from old value: {direction}')
    if candidate_next_length == min_length:
        direction = +1
    elif candidate_next_length == max_length:
        direction = -1
    logger.debug(f'Updated direction to new value: {direction}')

    # Try progressively smaller steps until we find a valid length
    logger.debug('Trying progressively smaller steps')
    next_length_step = step
    while next_length_step > 0.1 / 4:  # Reasonable numerical precision limit
        next_length = length + direction * next_length_step

        while min_length <= next_length <= max_length:
            if next_length not in tried_lengths:
                return next_length + direction * next_length_step

            next_length += direction * next_length_step

        # If no valid length found with current step, reduce it
        next_length_step /= 2

    # Try random length for the last resort
    logger.debug('Trying random lengths')
    for _ in range(500):
        random_length = random.uniform(
            min_length,
            max_length,
        )

        min_distance_to_tried = min(
            abs(random_length - tried_length) for tried_length in tried_lengths
        )

        if random_length not in tried_lengths and min_distance_to_tried > 0.1:
            return random_length

    raise RuntimeError(
        f'Could not find valid length between {min_length} and {max_length} '
        f'even with minimum step size or random lengths.'
    )
