# External imports
import concurrent.futures as cf
from typing import List, Literal, Union, Dict
from typing_extensions import TypedDict, Optional
import os
import json
import time
import msvcrt
import multiprocessing

# Internal imports
from DVCModel import (
    DVCModel,
    Configuration,
    get_line,
    adjust_line_length,
)
from DVCModel.statics import try_to_calculate_statics_until_convergence
from setup_logging import setup_logging
from data.inputs import get_inputs


logger = multiprocessing.get_logger()

OUTPUT_DIRPATH = r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle'


LIST_OF_ANALYSIS_IDS: List[str] = [
    '0361',
    '0393',
    '0425',
    '0432',
    '0512',
    '0523',
    '0529',
    '0553',
    '0563',
    '0567',
    '0575',
    '0606',
    '0614',
    '0662',
    '0679',
    '0692',
    '0694',
    '0713',
    '0748',
    # '0752',
    '0770',
]

# Assume that the buoys and deadweights are the same for all analysis IDs
INPUTS = get_inputs('0752')

SUB_MASS = [buoy['submerged_mass'] for buoy in INPUTS['available_buoys']]

MASS = [deadweight['mass'] for deadweight in INPUTS['available_deadweights']]


CONFIGURATIONS: List[Configuration] = [
    {'buoys': [], 'deadweights': [(3, MASS[0])]},
    {'buoys': [], 'deadweights': [(3, MASS[0]), (3, MASS[0])]},
    {'buoys': [], 'deadweights': [(3, MASS[0]), (6, MASS[0])]},
    {'buoys': [], 'deadweights': [(6, MASS[0])]},
    {'buoys': [], 'deadweights': [(6, MASS[0]), (6, MASS[0])]},
    {'buoys': [], 'deadweights': [(9, MASS[0])]},
    {'buoys': [], 'deadweights': [(9, MASS[0]), (9, MASS[0])]},
    {'buoys': [], 'deadweights': [(12, MASS[0])]},
    {'buoys': [], 'deadweights': [(12, MASS[0]), (12, MASS[0])]},
    {'buoys': [], 'deadweights': []},
    {'buoys': [(3, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(3, SUB_MASS[0]), (3, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(3, SUB_MASS[0]), (6, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(6, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(6, SUB_MASS[0]), (6, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(9, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(9, SUB_MASS[0]), (9, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(12, SUB_MASS[0])], 'deadweights': []},
    {'buoys': [(12, SUB_MASS[0]), (12, SUB_MASS[0])], 'deadweights': []},
]


LINE_LENGTHS_AS_PERCENTAGE_OF_WATER_DEPTH = [
    0.92,
    0.94,
    0.95,
    0.96,
    0.962,
    0.964,
    0.966,
    0.968,
    0.97,
    0.972,
    0.974,
    0.98,
]


def _main():
    setup_logging()

    for analysis_id in LIST_OF_ANALYSIS_IDS:
        try:
            inputs = get_inputs(analysis_id)

            analysis_dirpath = os.path.join(OUTPUT_DIRPATH, analysis_id)
            os.makedirs(analysis_dirpath, exist_ok=True)

            dvc_model = DVCModel(
                inputs=inputs,
            )

            dvc_model.SaveData(
                path=f'{analysis_dirpath}\\base_model.dat',
            )

            config_yml_paths = _create_configuration_ymls(
                dvc_model=dvc_model,
                dirpath=analysis_dirpath,
            )

            # Create a JSON file to store the results
            json_filepath = os.path.join(analysis_dirpath, 'results.json')
            with open(json_filepath, 'w') as f:
                json.dump({}, f)

            max_workers = min(os.cpu_count() or 1, len(config_yml_paths))
            logger.info(
                f'Starting parallel processing with {max_workers} workers'
            )

            with cf.ProcessPoolExecutor(max_workers=max_workers) as executor:
                futures = [
                    executor.submit(
                        process_single_config,
                        config_path,
                        json_filepath,
                    )
                    for config_path in config_yml_paths
                ]

                # Wait for all tasks to complete and handle any exceptions
                for future in cf.as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        logger.error(
                            f'Error processing configuration: {str(e)}'
                        )

        except Exception as e:
            logger.error(
                f'Error processing analysis ID {analysis_id}: {str(e)}'
            )


class ConfigResults(TypedDict):
    configuration: Configuration
    results: List['IterationResult']


def process_single_config(config_yml_path: str, json_filepath: str) -> None:
    """Process a single configuration file and safely update the results JSON"""
    config_name = os.path.basename(config_yml_path)

    dvc_model = DVCModel(filepath=config_yml_path)
    config_results = _run_iteration_for_line_lengths(dvc_model=dvc_model)

    # Safely update the JSON file with Windows file locking
    max_retries = 10
    retry_delay = 0.5  # seconds

    for attempt in range(max_retries):
        try:
            # Try to open and lock the file
            with open(json_filepath, 'r+b') as f:
                try:
                    # Try to acquire lock
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)

                    # Read current results
                    f.seek(0)
                    try:
                        all_results = json.load(f)
                    except json.JSONDecodeError:
                        all_results: Dict[
                            str,
                            ConfigResults,
                        ] = {}

                    # Update results
                    all_results[config_name] = {
                        'configuration': dvc_model.GetConfiguration(),
                        'results': config_results,
                    }

                    # Write back to file
                    f.seek(0)
                    f.truncate()
                    json_str = json.dumps(all_results, indent=4)
                    f.write(json_str.encode())

                finally:
                    # Always try to release the lock
                    try:
                        f.seek(0)
                        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                    except (IOError, OSError):
                        pass  # Ignore errors during unlock

                # If we got here, we succeeded
                break

        except (IOError, OSError):
            if attempt == max_retries - 1:  # Last attempt
                logger.error(
                    f'Failed to update results after {max_retries} attempts'
                )
                raise
            time.sleep(retry_delay)
            continue


def _create_configuration_ymls(
    dvc_model: DVCModel,
    dirpath: str,
) -> List[str]:
    paths: List[str] = []

    for i, configuration in enumerate(CONFIGURATIONS):
        config_number = i + 1

        dvc_model.SetConfiguration(configuration)

        confi_path = os.path.join(dirpath, f'config_{config_number}.yml')
        dvc_model.SaveData(path=confi_path)
        paths.append(confi_path)

    return paths


class ConvergedIterationResult(TypedDict):
    """Type definition for a converged iteration result"""

    length: float
    angle: float
    clearance: float
    converged: Literal[True]


class NotConvergedIterationResult(TypedDict):
    """Type definition for a non-converged iteration result"""

    length: float
    clearance: Optional[float]
    angle: Optional[float]
    converged: Literal[False]


IterationResult = Union[ConvergedIterationResult, NotConvergedIterationResult]


class Iteration(TypedDict):
    line_length: float
    angle: float
    clearance: float


def _run_iteration_for_line_lengths(
    dvc_model: DVCModel,
) -> List[IterationResult]:
    results: List[IterationResult] = []

    model = dvc_model.GetModel()
    water_depth = model.environment.WaterDepth

    for line_length_percentage in LINE_LENGTHS_AS_PERCENTAGE_OF_WATER_DEPTH:
        line_length = line_length_percentage * water_depth
        logger.info(f'Running iteration for line length: {line_length}')
        adjust_line_length(
            line=get_line(model=model),
            new_length=line_length,
        )

        try:
            try_to_calculate_statics_until_convergence(
                model=model,
            )
            model_results = dvc_model.GetResults()
            results.append(
                {
                    'converged': True,
                    'length': line_length,
                    'angle': model_results['vcm_rotation_2'],
                    'clearance': model_results[
                        'line_min_vertical_seabed_clearance'
                    ],
                }
            )

        except Exception:
            results.append(
                {
                    'converged': False,
                    'length': line_length,
                    'angle': None,
                    'clearance': None,
                }
            )

    return results


if __name__ == '__main__':
    _main()
