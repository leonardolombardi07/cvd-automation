# External imports
import OrcFxAPI  # type: ignore
import time
import logging
from typing import List, Union, cast
from scipy.interpolate import make_interp_spline  # type: ignore
from scipy.optimize import differential_evolution  # type: ignore

# Internal imports
from ..shared_types import (
    VerticalizationIteration,
    ConvergedVerticalizationIteration,
    VerticalizationResult,
    SearchBounds,
)
from ..constants import (
    BEST_INITIAL_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
    MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
    MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
    DEFAULT_VERTICALIZATION_TIMEOUT,
    INCREASED_STATICS_TOLERANCE,
)
from ....shared_types import (
    AnalysisType,
    SeabedProfileType,
)
from ..utils import (
    needs_dredging,
    is_valid_iteration,
    run_iteration,
)
from ....utils import (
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
    timeout: int = DEFAULT_VERTICALIZATION_TIMEOUT,
    historical_data: Union[
        List[VerticalizationIteration],
        None,
    ] = None,
) -> VerticalizationResult:
    default_statics_tolerance = model.general.StaticsTolerance
    water_depth: float = model.environment.WaterDepth

    def _verticalize_with_tolerance(
        tolerance: float,
        initial_length: float,
    ) -> VerticalizationResult:
        adjust_model_to_case(
            model=model,
            target_case='static',
        )

        model.general.StaticsTolerance = tolerance

        water_depth: float = model.environment.WaterDepth

        bounds: SearchBounds = {
            'min_length': MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH
            * water_depth,
            'max_length': MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH
            * water_depth,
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
                adjust_VCM_A0=False,
            )

            iterations.append(iteration)

            if needs_dredging(iteration=iteration, bounds=bounds):
                logger.info(
                    'Verticalization search indicates dredging is needed.'
                )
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

            length = _prepare_next_iteration(
                model=model,
                default_tolerance=default_statics_tolerance,
                iterations=iterations,
                bounds=bounds,
                historical_data=historical_data,
            )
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

    try:
        increased_tolerance_verticalization = _verticalize_with_tolerance(
            initial_length=BEST_INITIAL_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH
            * water_depth,
            tolerance=INCREASED_STATICS_TOLERANCE,
        )

        if increased_tolerance_verticalization['status'] == 'success':
            return _verticalize_with_tolerance(
                initial_length=get_length(model=model),
                tolerance=default_statics_tolerance,
            )

        return increased_tolerance_verticalization

    finally:
        model.general.StaticsTolerance = default_statics_tolerance
        run_iteration(
            model=model,
            length=get_length(model=model),
            analysis_type=analysis_type,
            seabed_profile_type=seabed_profile_type,
            expected_VCM_A0=expected_VCM_A0,
            adjust_VCM_A0=False,
        )


CRITICAL_ZONE_ANGLE_THRESHOLD = 5  # deg
HIGH_CLEARANCE_THRESHOLD = 6  # m

NOT_CONVERGED_LENGTH_STEP = 1.0  # m

MINIMUM_CRITICAL_ZONE_LENGTH_STEP = 0.1  # m
MAXIMUM_CRITICAL_ZONE_LENGTH_STEP = 1.0  # m

MINIMUM_HIGH_CLEARANCE_LENGTH_STEP = 1.0  # m
MAXIMUM_HIGH_CLEARANCE_LENGTH_STEP = 30.0  # m

MINIMUM_OUT_OF_CRITICAL_ZONE_LENGTH_STEP = 1.0  # m
MAXIMUM_OUT_OF_CRITICAL_ZONE_LENGTH_STEP = 5  # m

MINIMUM_SEABED_CONTACT_LENGTH_STEP = 0.5  # m
MAXIMUM_SEABED_CONTACT_LENGTH_STEP = 5.0  # m


def _prepare_next_iteration(
    model: OrcFxAPI.Model,
    default_tolerance: float,
    iterations: List[VerticalizationIteration],
    bounds: SearchBounds,
    historical_data: Union[
        List[VerticalizationIteration],
        None,
    ],
) -> float:
    last_iteration = iterations[-1]

    # If didn't converge, decrease length to find a stable point
    if not last_iteration['converged']:
        return last_iteration['length'] - NOT_CONVERGED_LENGTH_STEP

    last_iteration = cast(ConvergedVerticalizationIteration, last_iteration)
    current_length = last_iteration['length']
    current_clearance = last_iteration['clearance']
    current_angle = last_iteration['angle']

    predicted_length = _predict_next_length(
        iterations=iterations,
        current_length=current_length,
        current_angle=current_angle,
        bounds=bounds,
        historical_data=historical_data,
    )
    predicted_step = predicted_length - current_length

    logger.info(
        f'Predicted length: {predicted_length:.2f}m, step: {predicted_step:.2f}m'
    )

    def _step_in_bounds(
        value: float,
        min_value: float,
        max_value: float,
    ) -> float:
        # abs of value should be in bounds, but sign should be preserved
        sign = 1 if value > 0 else -1
        max_abs_value = max(min(abs(value), max_value), min_value)
        return sign * max_abs_value

    if current_clearance <= 0:
        model.general.StaticsTolerance = INCREASED_STATICS_TOLERANCE

        # If clearance is negative, go back
        return current_length - abs(
            _step_in_bounds(
                value=predicted_step,
                min_value=MINIMUM_SEABED_CONTACT_LENGTH_STEP,
                max_value=MAXIMUM_SEABED_CONTACT_LENGTH_STEP,
            )
        )

    else:  # clearance > 0
        if abs(current_angle) >= CRITICAL_ZONE_ANGLE_THRESHOLD:
            model.general.StaticsTolerance = INCREASED_STATICS_TOLERANCE

            if current_clearance >= HIGH_CLEARANCE_THRESHOLD:
                abs_step = abs(
                    _step_in_bounds(
                        value=predicted_step,
                        min_value=MINIMUM_HIGH_CLEARANCE_LENGTH_STEP,
                        max_value=MAXIMUM_HIGH_CLEARANCE_LENGTH_STEP,
                    )
                )
                return current_length + abs_step

            direction = 1 if current_angle > 0 else -1
            abs_step = abs(
                _step_in_bounds(
                    value=predicted_step,
                    min_value=MINIMUM_OUT_OF_CRITICAL_ZONE_LENGTH_STEP,
                    max_value=MAXIMUM_OUT_OF_CRITICAL_ZONE_LENGTH_STEP,
                )
            )

            return current_length + direction * abs_step

        else:  #  abs(current_angle) < 5
            model.general.StaticsTolerance = default_tolerance

            direction = 1 if current_angle > 0 else -1
            abs_step = abs(
                _step_in_bounds(
                    value=predicted_step,
                    min_value=MINIMUM_CRITICAL_ZONE_LENGTH_STEP,
                    max_value=MAXIMUM_CRITICAL_ZONE_LENGTH_STEP,
                )
            )
            return current_length + direction * abs_step


def _predict_next_length(
    iterations: List[VerticalizationIteration],
    current_length: float,
    current_angle: float,
    bounds: SearchBounds,
    historical_data: Union[
        List[VerticalizationIteration],
        None,
    ],
) -> float:
    target_angle = (bounds['max_angle'] + bounds['min_angle']) / 2
    converged_iterations = cast(
        List[ConvergedVerticalizationIteration],
        [it for it in iterations if it['converged']],
    )

    # If len(converged_iterations) > 5 and it has positive and negative angles, use historical data
    if (
        len(converged_iterations) > 5
        and any(it['angle'] < 0 for it in converged_iterations)
        and any(it['angle'] > 0 for it in converged_iterations)
    ):
        logger.info(
            'Predicted length with interpolation: using converged iterations'
        )
        return _predict_length_from_interpolation(
            current_length=current_length,
            data=converged_iterations,
            bounds=bounds,
        )

    if historical_data:
        logger.info(
            'Predicted length with interpolation: using historical data'
        )
        return _predict_length_from_interpolation(
            current_length=current_length,
            data=cast(
                List[ConvergedVerticalizationIteration],
                [it for it in historical_data if it['converged']],
            ),
            bounds=bounds,
        )

    """
        k = final_angle - initial_angle / final_length - initial_length
        We have initial angle and length, the final angle is the target angle
        so we can calculate the final length.

        Considering k = x (every increase of 1 meters in length, the angle decreases by 1 degree)

        final_length = initial_length + (target_angle - initial_angle) / x
    """
    logger.info(
        'Predicted length with formula: current_length + (target_angle - current_angle) / -1'
    )

    return current_length + (target_angle - current_angle) / -1


def _predict_length_from_interpolation(
    current_length: float,
    data: List[ConvergedVerticalizationIteration],
    bounds: SearchBounds,
) -> float:
    data = sorted(
        # Data NEEDS to be sorted by length to be interpolated
        data,
        key=lambda it: it['length'],
    )

    # Remove duplicates (if any)
    data = [
        it
        for i, it in enumerate(data)
        if i == 0 or it['length'] != data[i - 1]['length']
    ]

    lengths = [it['length'] for it in data]
    angles = [it['angle'] for it in data]

    predict_angle_for_length = make_interp_spline(  # type: ignore
        # The returned value is a function that can be called with a length
        lengths,
        angles,
        k=1,  # Linear interpolation
    )

    target_angle = (bounds['max_angle'] + bounds['min_angle']) / 2

    try:

        def _func(length: float) -> float:
            return abs(predict_angle_for_length(length) - target_angle)  # type: ignore

        result = differential_evolution(  # type: ignore
            func=_func,
            bounds=[
                (bounds['min_length'], bounds['max_length']),
            ],
        )

        logger.info('Predicted with root scalar')

        return result.root  # type: ignore

    except Exception:
        logger.error(
            'Failed to predict next length using interpolation, falling back to default'
        )

        return current_length + (target_angle - angles[-1]) / -1
