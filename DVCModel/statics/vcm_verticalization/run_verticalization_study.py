# External imports
import OrcFxAPI  # type: ignore
import logging
import time

from typing import (
    List,
    TypedDict,
    Union,
)

# Internal imports
from ...shared_types import (
    AnalysisType,
    SeabedProfileType,
)
from ...utils import (
    adjust_length,
    adjust_seabed,
)
from ...results import (
    get_line_min_vertical_seabed_clearance,
    get_vcm_rotation_2,
)
from ..convergence import (
    try_to_calculate_statics_until_convergence,
    smart_calculate_statics,
    DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK,
    DEFAULT_SECONDS_TO_ABORT_QUICK,
)
from .constants import (
    MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
    MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
    DEFAULT_VERTICALIZATION_STUDY_LENGTH_STEP,
)
from .shared_types import VerticalizationIteration


logger = logging.getLogger(__name__)


class VerticalizationStudyResult(TypedDict):
    iterations: List[VerticalizationIteration]


def run_verticalization_study(
    model: OrcFxAPI.Model,
    analysis_type: AnalysisType,
    seabed_profile_type: SeabedProfileType,
    length_step: int = DEFAULT_VERTICALIZATION_STUDY_LENGTH_STEP,
    statics_tolerance: Union[float, None] = None,
    seconds_to_fallback_to_quick: int = DEFAULT_SECONDS_TO_FALLBACK_TO_QUICK,
    seconds_to_abort_quick: int = DEFAULT_SECONDS_TO_ABORT_QUICK,
    min_length_as_percentage_of_water_depth: float = MINIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
    max_length_as_percentage_of_water_depth: float = MAXIMUM_LENGTH_AS_PERCENTAGE_OF_WATER_DEPTH,
) -> VerticalizationStudyResult:
    iterations: List[VerticalizationIteration] = []

    if statics_tolerance is not None:
        model.general.StaticTolerance = statics_tolerance

    def _get_lengths():
        water_depth: float = model.environment.WaterDepth
        min_length = water_depth * min_length_as_percentage_of_water_depth
        max_length = water_depth * max_length_as_percentage_of_water_depth
        lengths = [
            length * length_step
            for length in range(
                int(min_length / length_step),
                int(max_length / length_step) + 1,
                1,
            )
        ]

        # Reverse the list to start with the longest length
        lengths.reverse()

        return lengths

    lenghts = _get_lengths()
    logger.info(f'Lengths to iterate: {lenghts}')
    for length in lenghts:
        start = time.time()

        try:
            adjust_length(
                model=model,
                new_length=length,
            )

            try_to_calculate_statics_until_convergence(
                model=model,
                seconds_to_fallback_to_quick=seconds_to_fallback_to_quick,
                seconds_to_abort_quick=seconds_to_abort_quick,
            )

            adjust_seabed(
                model=model,
                seabed_profile_type=seabed_profile_type,
            )

            smart_calculate_statics(
                model=model,
            )

            min_vertical_seabed_clearance = (
                get_line_min_vertical_seabed_clearance(
                    model=model,
                    analysis_type=analysis_type,
                )
            )

            vcm_rotation_2 = get_vcm_rotation_2(
                model=model,
            )

            iterations.append(
                {
                    'converged': True,
                    'length': length,
                    'angle': vcm_rotation_2,
                    'clearance': min_vertical_seabed_clearance,
                    'seconds_to_run': time.time() - start,
                }
            )

        except Exception:
            iterations.append(
                {
                    'converged': False,
                    'length': length,
                    'angle': None,
                    'clearance': None,
                    'seconds_to_run': time.time() - start,
                }
            )

        finally:
            last_iteration = iterations[-1]
            logger.info(
                f'Length: {last_iteration["length"]}, '
                f'Converged: {last_iteration["converged"]}, '
                f'Angle: {last_iteration["angle"]}, '
                f'Clearance: {last_iteration["clearance"]}, '
                f'Seconds to run: {last_iteration["seconds_to_run"]}'
            )

    return {
        'iterations': iterations,
    }
