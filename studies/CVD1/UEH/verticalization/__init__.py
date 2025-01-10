# External imports
import concurrent.futures as cf
import json
import time
from datetime import datetime
import os
from typing import TypedDict, Dict, List

# Internal imports
from DVCModel import (
    DVCModel,
    VerticalizationResult,
    VerticalizationResultStatus,
    ALL_VERTICALIZATION_RESULT_STATUS,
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


class AnalysisOutput(TypedDict):
    verticalization_result: VerticalizationResult
    seconds_to_run: float


BenchmarkOutputPerAnalysis = Dict[
    str,  # analysis_id
    AnalysisOutput,
]


class BenchmarkStatistics(TypedDict):
    average_seconds_to_run: float
    min_seconds_to_run: float
    max_seconds_to_run: float
    status_count: Dict[
        VerticalizationResultStatus,
        int,
    ]


class BenchmarkRun(TypedDict):
    inputs: BenchmarkInputs
    outputs: BenchmarkOutputPerAnalysis
    statistics: BenchmarkStatistics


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

    with cf.ProcessPoolExecutor() as executor:
        futures = {
            analysis_id: executor.submit(
                fn=_run_analysis,
                analysis_id=analysis_id,
            )
            for analysis_id in inputs['analysis_ids']
        }

        for analysis_id, future in futures.items():
            benchmark_outputs[analysis_id] = future.result()

    benchmark_run: BenchmarkRun = {
        'inputs': inputs,
        'outputs': benchmark_outputs,
        'statistics': {
            'average_seconds_to_run': sum(
                output['seconds_to_run']
                for output in benchmark_outputs.values()
            )
            / len(benchmark_outputs),
            'min_seconds_to_run': min(
                output['seconds_to_run']
                for output in benchmark_outputs.values()
            ),
            'max_seconds_to_run': max(
                output['seconds_to_run']
                for output in benchmark_outputs.values()
            ),
            'status_count': {
                status: sum(
                    1
                    for output in benchmark_outputs.values()
                    if output['verticalization_result']['status'] == status
                )
                for status in ALL_VERTICALIZATION_RESULT_STATUS
            },
        },
    }

    with open(output_filepath, 'w') as f:
        json.dump(benchmark_run, f, indent=4)


def _run_analysis(analysis_id: AnalysisId) -> AnalysisOutput:
    cleanup_logging = logger_manager.start_logging(
        filename=f'{analysis_id}.log',
    )

    try:
        dvc_model = DVCModel(
            inputs=get_inputs(analysis_id),
        )

        start = time.time()

        vert_result = dvc_model.Verticalize()

        return {
            'verticalization_result': vert_result,
            'seconds_to_run': time.time() - start,
        }

    finally:
        cleanup_logging()


def _get_benchmark_filename():
    return f'benchmark_{datetime.now().strftime("%Y-%m-%d_%H-%M-%S")}.json'
