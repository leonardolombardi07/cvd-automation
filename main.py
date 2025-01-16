# Internal imports
from data.inputs import get_inputs

# from studies.CVD1.UEH.verticalization import run_verticalization_benchmark
# from studies.CVD1.UEH.verticalization.dashboard.verticalization_dashboard import (
#     get_verticalization_analysis_benchmark_app,
# )

from genetic_algorithm.tcc import run_genetic_algorithm
from logger import ParallelLoggerManager

# from DVCModel import DVCModel

logger_manager = ParallelLoggerManager(
    log_files_dirpath=r'logs',
)


def _main():
    run_genetic_algorithm(
        user_parameters={
            'analysis_inputs': get_inputs('0361'),
            'max_number_of_generations': 10,
            'recommended_configurations': [],
        }
    )

    # cleanup = logger_manager.start_logging(
    #     filename='verticalization.log',
    # )

    # get_verticalization_analysis_benchmark_app().run_server(  # type: ignore
    #     debug=True,
    # )

    # inputs = get_inputs('0692')
    # dvc_model = DVCModel(
    #     inputs=inputs,
    # )
    # avaliable_buoys = inputs['available_buoys']
    # dvc_model.SetConfiguration(
    #     {
    #         'buoys': [(3, avaliable_buoys[0]['submerged_mass'])],
    #         'deadweights': [],
    #     }
    # )
    # dvc_model.Verticalize()

    # run_verticalization_benchmark(
    #     inputs={
    #         'analysis_ids': ALL_ANALYSIS_IDS,
    #         'configurations': [
    #             {'buoys': [(3, 114)], 'deadweights': []},
    #             {'buoys': [(3, 114), (3, 114)], 'deadweights': []},
    #             {'buoys': [(6, 114)], 'deadweights': []},
    #             {'buoys': [(6, 114), (6, 114)], 'deadweights': []},
    #             {'buoys': [(3, 754)], 'deadweights': []},
    #             {'buoys': [], 'deadweights': [(3, 0.12)]},
    #             {'buoys': [], 'deadweights': [(3, 0.12), (3, 0.12)]},
    #         ],
    #     },
    #     output_dirpath=r'C:\software\cvd_automation\studies\CVD1\UEH\verticalization',
    # )

    # cleanup()


if __name__ == '__main__':
    _main()
