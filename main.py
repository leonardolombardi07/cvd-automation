# Internal imports
# from genetic_algorithm.pygad_test import run_genetic_algorithm
# from genetic_algorithm.tcc import run_genetic_algorithm
from data.inputs import get_inputs

# from studies.CVD1.UEH.verticalization import run_verticalization_benchmark
from DVCModel import DVCModel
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

    study_result = dvc_model.RunVerticalizationStudy(
        length_step=20,
        seconds_to_abort_quick=80,
    )
    with open('study_result.json', 'w') as f:
        json.dump(study_result, f, indent=4)

    # dvc_model.SaveData(path='data.yml')
    dvc_model.Verticalize(
        historical_data=study_result['iterations'],
    )

    cleanup()


if __name__ == '__main__':
    _main()
