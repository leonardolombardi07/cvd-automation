# Internal imports
# from genetic_algorithm.pygad_test import run_genetic_algorithm
from genetic_algorithm.tcc import run_genetic_algorithm
from data.inputs import get_inputs
# from setup_logging import setup_logging
# from data.studies.CVD1.UEH.verticalization import run_verticalization_benchmark


def _main():
    # run_verticalization_benchmark(
    #     inputs={},
    #     analysis_ids=[
    #         '0748',
    #         '0752',
    #     ],
    #     output_dirpath=r'C:\software\DVCModel\data\studies\CVD1\UEH\verticalization',
    # )

    run_genetic_algorithm(
        analysis_inputs=get_inputs('0553'),
        num_of_generations=10,
    )


if __name__ == '__main__':
    _main()
