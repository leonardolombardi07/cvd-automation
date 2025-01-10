import json
from typing import List, TypedDict, Union, Literal, Optional, Any, Dict
import numpy as np
from scipy.interpolate import interp1d


def _get_results_path(analysis_id: str) -> str:
    return f'C:\\software\\cvd_automation\\studies\\CVD1\\UEH\\vcm_angle\\{analysis_id}\\results.json'


json_files = [
    _get_results_path('0361'),
    # _get_results_path('0393'),
    _get_results_path('0432'),
    _get_results_path('0512'),
    _get_results_path('0523'),
    _get_results_path('0529'),
    _get_results_path('0553'),
    _get_results_path('0563'),
    _get_results_path('0614'),
    _get_results_path('0662'),
    _get_results_path('0679'),
    _get_results_path('0692'),
    _get_results_path('0752'),
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0361\results.json',
    # # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0393\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0432\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0512\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0523\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0529\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0553\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0563\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0614\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0662\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0679\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0692\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0752\results.json',
]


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


class ConfigResults(TypedDict):
    configuration: Any
    results: List[IterationResult]


Data = Dict[
    str,  # Config id
    ConfigResults,
]


class CorrelationResults(TypedDict):
    length_to_angle: Union[float, None]
    """How much increasing 1m in length affects the angle"""

    length_to_clearance: Union[float, None]
    """How much increasing 1m in length affects the clearance"""


CorrelationResultsByConfig = Dict[
    str,  # config_id
    CorrelationResults,
]

Results = Dict[
    str,  # analysis_id
    CorrelationResultsByConfig,
]


def main():
    results: Results = {}
    for json_path in json_files:
        # C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0752\results.json'
        # 0752 from the path is the analysis id
        analysis_id = json_path.split('\\')[-2]
        correlation_results = _analyse_corrrelations(json_path)

        results[analysis_id] = correlation_results

    with open('correlation_results.json', 'w') as f:
        json.dump(results, f, indent=4)


def _analyse_corrrelations(
    json_path: str,
) -> CorrelationResultsByConfig:
    results_by_config: CorrelationResultsByConfig = {}

    with open(json_path, 'r') as f:
        results: Data = json.load(f)

    for config_id, config_results in results.items():
        results_by_config[config_id] = _analyse_correlations_for_config(
            config_results=config_results,
        )

    return results_by_config


def _analyse_correlations_for_config(
    config_results: ConfigResults,
) -> CorrelationResults:
    results: CorrelationResults = {
        'length_to_angle': None,
        'length_to_clearance': None,
    }

    # Filter out non-converged results
    converged_results = [
        result for result in config_results['results'] if result['converged']
    ]
    if not converged_results:
        return results

    # Sort by length
    converged_results.sort(key=lambda x: x['length'])

    # Calculate the correlation between length and angle
    lengths = [result['length'] for result in converged_results]
    angles = [result['angle'] for result in converged_results]
    clearances = [result['clearance'] for result in converged_results]

    # Calculate the correlation between length and angle
    results['length_to_angle'] = _calculate_correlation(lengths, angles)
    results['length_to_clearance'] = _calculate_correlation(lengths, clearances)

    return results


def _calculate_correlation(
    x: List[float],
    y: List[float],
) -> float:
    """
    Calculate the correlation between two lists of values x and y.
    Returns the average rate of change (slope) of y with respect to x.

    Args:
        x: List of x values (lengths)
        y: List of y values (angles or clearances)

    Returns:
        float: Average rate of change of y with respect to x
    """
    # Convert lists to numpy arrays for calculations
    x_array = np.array(x)
    y_array = np.array(y)

    # Create an interpolation function
    # Using 'linear' interpolation to get the slope between points
    f = interp1d(x_array, y_array, kind='linear')

    # Calculate the average slope across the range
    # Take small steps across the range to get a good average
    x_min, x_max = x_array.min(), x_array.max()
    num_points = 100
    x_eval = np.linspace(x_min, x_max, num_points)
    y_eval = f(x_eval)

    # Calculate the average slope
    # Using np.diff to get changes between consecutive points
    dx = np.diff(x_eval)
    dy = np.diff(y_eval)
    print(f'dx: {dx}')
    print(f'dy: {dy}')
    slopes = dy / dx

    # Return the mean slope
    return float(np.mean(slopes))


if __name__ == '__main__':
    main()
