# Internal imports
# from genetic_algorithm.pygad_test import run_genetic_algorithm
# from genetic_algorithm.tcc import run_genetic_algorithm
from data.inputs import get_inputs
import logging

# from studies.CVD1.UEH.verticalization import run_verticalization_benchmark
from DVCModel import (
    DVCModel,
    Configuration,
    get_length,
    ConfigurationBuoy,
    ConfigurationDeadweight,
)
from logger import ParallelLoggerManager
import json


logger_manager = ParallelLoggerManager(
    log_files_dirpath='logs',
)


def _main():
    # run_verticalization_benchmark(
    #     inputs={
    #         'analysis_ids': [
    #             '0361',
    #         ]
    #     },
    #     output_dirpath=r'C:\software\cvd_automation\studies\CVD1\UEH\verticalization',
    # )

    # run_genetic_algorithm(
    #     analysis_inputs=get_inputs('0553'),
    #     num_of_generations=10,
    # )

    cleanup = logger_manager.start_logging(
        filename='main.log',
    )
    dvc_model = DVCModel(
        inputs=get_inputs('0679'),
    )

    # study_result = dvc_model.RunVerticalizationStudy(
    #     length_step=20,
    #     seconds_to_abort_quick=80,
    # )
    # with open('study_result.json', 'w') as f:
    #     json.dump(study_result, f, indent=4)

    # dvc_model.SaveData(path='data.yml')
    dvc_model.Verticalize(
        # historical_data=study_result['iterations'],
    )

    base_config_verticalized_length = get_length(
        model=dvc_model.GetModel(),
    )
    logging.info('Verticalization completed.')

    logging.info('Setting new configuration\n\n')
    dvc_model.SetConfiguration(
        {
            'buoys': [(3, 114)],
            'deadweights': [],
        }
    )

    def _get_initial_length() -> float:
        adjustment = _get_configuration_length_adjustment(
            config=dvc_model.GetConfiguration(),
        )
        return base_config_verticalized_length + adjustment

    dvc_model.Verticalize(
        initial_length=_get_initial_length(),
    )

    logging.info('Setting new configuration (754kgf)\n\n')
    dvc_model.SetConfiguration(
        {
            'buoys': [(3, 754)],
            'deadweights': [],
        }
    )

    dvc_model.Verticalize(
        initial_length=_get_initial_length(),
    )

    cleanup()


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


if __name__ == '__main__':
    _main()
