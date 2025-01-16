# External imports
from typing import (
    Literal,
    Dict,
    Final,
)

# Internal imports
from DVCModel import DVCModel
from ..shared_types import (
    Number,
)

HashedIndividual = str

MEMOIZED_FITNESSES: Dict[
    HashedIndividual,
    Number,  # Fitness score
] = {}


ResultType = Literal[
    'line_curvature',
    'bending_restrictor_max_bending_moment',
    'bending_restrictor_max_shear_force',
    'vcm_bending_moment',
    'vcm_shear_force',
    'vcm_tension_force',
]

RESULT_WEIGHTS: Final[Dict[ResultType, Number]] = {
    'line_curvature': 2.0,
    'bending_restrictor_max_bending_moment': 1.0,
    'bending_restrictor_max_shear_force': 1.0,
    'vcm_bending_moment': 1.2,
    'vcm_shear_force': 1.2,
    'vcm_tension_force': 1.2,
}
"""Results weights evaluate the importance of each result type 
in the fitness calculation. 
The higher the weight, the more important the result type is in 
the fitness calculation."""

PENALTY_MULTIPLIERS: Final[Dict[ResultType, Number]] = {
    'line_curvature': 3.0,
    'bending_restrictor_max_bending_moment': 1.5,
    'bending_restrictor_max_shear_force': 1.5,
    'vcm_bending_moment': 1.8,
    'vcm_shear_force': 1.8,
    'vcm_tension_force': 1.8,
}
"""Penalty multipliers are used to penalize the fitness score 
when a result type exceeds its limits."""

REWARD_MULTIPLIERS: Final[Dict[ResultType, Number]] = {
    'line_curvature': 2.0,
    'bending_restrictor_max_bending_moment': 1.0,
    'bending_restrictor_max_shear_force': 1.0,
    'vcm_bending_moment': 1.2,
    'vcm_shear_force': 1.2,
    'vcm_tension_force': 1.2,
}
"""Reward multipliers are used to reward the fitness score
when a result type is within its limits."""

FITNESS_THRESHOLDS: Final[Dict[str, Number]] = {
    'FAILED_VERTICALIZATION': -1000,
    'INVALID_MODEL': -100,
    'VALID_MODEL': 0,
    'UNEXPECTED_ERROR': -500,
    'MAX_REWARD': 1000,
}
"""Fitness thresholds are used to set the base fitness score
for valid models, as well as the maximum reward and penalties
that can be applied to the fitness score."""


def calculate_results_fitness(
    model_path: str,
) -> Number:
    fitness_sum = 0

    dvc_model = DVCModel(filepath=model_path)
    configuration = dvc_model.GetConfiguration()

    hashed_configuration = str(configuration)
    if hashed_configuration in MEMOIZED_FITNESSES:
        return MEMOIZED_FITNESSES[hashed_configuration]

    try:
        vert_result = dvc_model.Verticalize()
        if vert_result['status'] != 'success':
            # TODO: analyze vert_result to determine how far from success
            # and adjust the penalty accordingly
            fitness_sum = FITNESS_THRESHOLDS['FAILED_VERTICALIZATION']
            return fitness_sum

        dvc_model.RunDynamicHeaveUp(
            options={
                # LLO: we don't need to wait the default time
                # to stabilize the flange loads
                # TODO: maybe make sure we use the default value in the last
                # generation or something
                'seconds_to_stabilize_flange_loads': 5,
            }
        )

        dynamic_results = dvc_model.GetResults()
        dynamic_validations = dvc_model.ValidateResults(results=dynamic_results)

        # Line
        line_mbr_val = dynamic_validations['line_minimum_bending_radius']
        if line_mbr_val is not None:
            curvature = 1 / line_mbr_val['value']
            max_curvature = 1 / line_mbr_val['lower_limit']
            fitness_sum += _calculate_load_contribution(
                result_type='line_curvature',
                value=curvature,
                limit=max_curvature,
            )

        # Bending restrictor
        br_val = dynamic_validations['bending_restrictor']
        if br_val is not None:
            br_bm_val = br_val['bending_moment']
            fitness_sum += _calculate_load_contribution(
                result_type='bending_restrictor_max_bending_moment',
                value=br_bm_val['value'],
                limit=br_bm_val['upper_limit'],
            )

            br_sf_val = br_val['shear_force']
            if br_sf_val is not None:
                fitness_sum += _calculate_load_contribution(
                    result_type='bending_restrictor_max_shear_force',
                    value=br_sf_val['value'],
                    limit=br_sf_val['upper_limit'],
                )

        # VCM
        vcm_envelope_val = dynamic_validations['vcm_envelope']
        if vcm_envelope_val is not None:
            vcm_bm_val = vcm_envelope_val['bending_moment']
            fitness_sum += _calculate_load_contribution(
                result_type='vcm_bending_moment',
                value=vcm_bm_val['value'],
                limit=vcm_bm_val['upper_limit'],
            )

            vcm_sf_val = vcm_envelope_val['shear_force']
            fitness_sum += _calculate_load_contribution(
                result_type='vcm_shear_force',
                value=vcm_sf_val['value'],
                limit=vcm_sf_val['upper_limit'],
            )

            vcm_tf_val = vcm_envelope_val['tension_force']
            fitness_sum += _calculate_load_contribution(
                result_type='vcm_tension_force',
                value=vcm_tf_val['value'],
                limit=vcm_tf_val['upper_limit'],
            )

        if dynamic_validations['is_valid_model']:
            return max(
                fitness_sum,
                FITNESS_THRESHOLDS['VALID_MODEL'],
            )

        else:
            return min(
                fitness_sum,
                FITNESS_THRESHOLDS['INVALID_MODEL'],
            )

    except Exception:
        # TODO: log and analyse the exception here to make a
        # better decision on the fitness score
        fitness_sum = FITNESS_THRESHOLDS['UNEXPECTED_ERROR']
        return fitness_sum

    finally:
        MEMOIZED_FITNESSES[hashed_configuration] = fitness_sum


def _calculate_load_contribution(
    result_type: ResultType,
    value: float,
    limit: float,
) -> float:
    # Calculate how far the value is from the limit as a percentage
    percentage_from_limit = (value - limit) / limit
    weight = RESULT_WEIGHTS[result_type]

    if percentage_from_limit > 0:  # Value exceeds limit
        # Apply penalty multiplier for exceeding limits
        penalty = (
            -1
            * weight
            * percentage_from_limit
            * PENALTY_MULTIPLIERS[result_type]
        )

        return max(
            penalty,
            -FITNESS_THRESHOLDS['MAX_REWARD'] / len(RESULT_WEIGHTS),
        )

    else:  # Value is within limits
        # Apply reward multiplier for being within limits
        reward = (
            weight
            * abs(percentage_from_limit)
            * REWARD_MULTIPLIERS[result_type]
        )

        # Cap the reward to avoid excessive values
        return min(
            reward,
            FITNESS_THRESHOLDS['MAX_REWARD'] / len(RESULT_WEIGHTS),
        )
