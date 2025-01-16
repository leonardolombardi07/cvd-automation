# External imports
import concurrent.futures as cf
import json
from datetime import datetime
import logging
import os
from typing import TypedDict, Dict, List

# Internal imports
from DVCModel import (
    DVCModel,
    VerticalizationResult,
    Configuration,
    ConfigurationBuoy,
    ConfigurationDeadweight,
    get_length,
)
from data.inputs import (
    get_inputs,
    AnalysisId,
    ALL_ANALYSIS_IDS,
)
from logger import ParallelLoggerManager


file_writable_now = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
logger_manager = ParallelLoggerManager(
    log_files_dirpath=f'logs\\verticalization_benchmark\\{file_writable_now}',
)


class BenchmarkInputs(TypedDict):
    analysis_ids: List[AnalysisId]
    configurations: List[Configuration]


class ResultForConfiguration(TypedDict):
    configuration: Configuration
    verticalization_result: VerticalizationResult


ResultForAnalysis = List[ResultForConfiguration]


BenchmarkOutputPerAnalysis = Dict[
    str,  # analysis_id
    ResultForAnalysis,
]


class BenchmarkRun(TypedDict):
    inputs: BenchmarkInputs
    outputs: BenchmarkOutputPerAnalysis


def run_verticalization_benchmark(
    inputs: BenchmarkInputs,
    output_dirpath: str,
):
    output_filepath = os.path.join(
        output_dirpath,
        _get_benchmark_filename(),
    )

    # Create file if it doesn't exist
    with open(output_filepath, 'w') as f:
        json.dump({}, f)

    # Validate analysis_ids
    for analysis_id in inputs['analysis_ids']:
        if analysis_id not in ALL_ANALYSIS_IDS:
            raise ValueError(f'Analysis id "{analysis_id}" has no JSON.')

    benchmark_outputs: BenchmarkOutputPerAnalysis = {}

    with cf.ProcessPoolExecutor(
        max_workers=(os.cpu_count() or 2) - 1
    ) as executor:
        futures = {
            analysis_id: executor.submit(
                _run_analysis_for_model,
                analysis_id=analysis_id,
                configurations=inputs['configurations'],
            )
            for analysis_id in inputs['analysis_ids']
        }

        for analysis_id, future in futures.items():
            try:
                benchmark_outputs[analysis_id] = future.result()
                with open(output_filepath, 'w') as f:
                    benchmark_run: BenchmarkRun = {
                        'inputs': inputs,
                        'outputs': benchmark_outputs,
                    }
                    json.dump(benchmark_run, f, indent=4)

            except Exception as e:
                logging.error(
                    f'Error while running analysis for {analysis_id}.'
                )
                logging.error(e)

            with open(output_filepath, 'w') as f:
                benchmark_run: BenchmarkRun = {
                    'inputs': inputs,
                    'outputs': benchmark_outputs,
                }
                json.dump(benchmark_run, f, indent=4)

    benchmark_run: BenchmarkRun = {
        'inputs': inputs,
        'outputs': benchmark_outputs,
    }

    with open(output_filepath, 'w') as f:
        json.dump(benchmark_run, f, indent=4)


def _run_analysis_for_model(
    analysis_id: AnalysisId,
    configurations: List[Configuration],
) -> ResultForAnalysis:
    cleanup_logging = logger_manager.start_logging(
        filename=f'{analysis_id}.log',
    )

    logging.info(f'Running analysis for {analysis_id}.')

    results: ResultForAnalysis = []

    try:
        logging.info(
            'Running verticalization for base configuration (no buoys or deadweights).'
        )
        dvc_model = DVCModel(
            inputs=get_inputs(analysis_id),
        )
        vert_result = dvc_model.Verticalize(
            # 10 minutes, we need to make sure we are going to verticalize
            timeout=60 * 10,
        )
        results.append(
            {
                'configuration': dvc_model.GetConfiguration(),
                'verticalization_result': vert_result,
            }
        )

        base_config_verticalized_length = get_length(
            model=dvc_model.GetModel(),
        )
        logging.info('Verticalization completed for base configuration.\n')

        for configuration in configurations:
            try:
                logging.info(
                    f'Running verticalization for configuration {configuration}.'
                )
                dvc_model.SetConfiguration(
                    configuration,
                    buoy_submerged_mass_match_strategy='nearest',
                    deadweight_mass_match_strategy='nearest',
                )

                initial_length_adjustment = (
                    _get_configuration_length_adjustment(
                        config=configuration,
                    )
                )

                initial_length = (
                    base_config_verticalized_length + initial_length_adjustment
                )

                logging.info(
                    f'Initial length for configuration {configuration}: {initial_length}.'
                )
                logging.info(
                    f'Base configuration length: {base_config_verticalized_length}.'
                )
                logging.info(
                    f'Initial length adjustment: {initial_length_adjustment}.\n'
                )

                vert_result = dvc_model.Verticalize(
                    initial_length=initial_length,
                )

                results.append(
                    {
                        'configuration': configuration,
                        'verticalization_result': vert_result,
                    }
                )
                logging.info(
                    f'Verticalization completed for configuration {configuration}.\n'
                )

            except Exception as e:
                logging.error(
                    f'Error while running verticalization for configuration {configuration}.'
                )
                logging.error(e)
                continue

        return results

    except Exception as exception:
        logging.exception(exception)
        raise exception

    finally:
        cleanup_logging()


def _get_configuration_length_adjustment(
    config: Configuration,
) -> float:
    # L = L0 - c/a
    # a = dangle / dlength
    # L0 = length of base configuration
    # We are returning -c/a

    a = -1  # This is a rough estimate

    buoys = config['buoys']
    deadweights = config['deadweights']

    def _get_buoy_contribution(buoy: ConfigurationBuoy) -> float:
        if isinstance(buoy[0], tuple):
            position = (buoy[0][0] + buoy[0][1]) / 2
        else:
            position = buoy[0]

        return (buoy[1]) / position

    def _get_deadweight_contribution(
        dw: ConfigurationDeadweight,
    ) -> float:
        return (dw[1] * 1000) / dw[0]

    sum_of_buoy_contributions = sum(
        _get_buoy_contribution(buoy) for buoy in buoys
    )
    sum_of_deadweight_contributions = sum(
        _get_deadweight_contribution(dw) for dw in deadweights
    )

    total_kg = sum_of_buoy_contributions - sum_of_deadweight_contributions

    # c/kg = k -> c = k * kg
    k = 0.04  #
    c = k * total_kg

    return -c / a


def _get_benchmark_filename():
    return f'benchmark_{datetime.now().strftime("%Y-%m-%d_%H-%M-%S")}.json'


################### RESULT ANALYSIS ###################

"""I want to:
1. Get the results from a json file
2. 
3. For each model (- or all models, the user must be able to select:
    2.1 Create a bar chart containing the verticalization result status in terms of percentage
    2.2 Show, as a big title statistics, the time to run the verticalization for the first configuration (if all selected, show average)
    2.3 Show a distribution of time to run the verticalization for all configurations (except first)
    2.4 Show the chart of angle (y axis) agains length for a given selected configuration
"""
