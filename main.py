# Internal imports
from genetic_algorithm.pygad_test import run_genetic_algorithm
from data.inputs import get_inputs
from setup_logging import setup_logging


def _main():
    setup_logging()

    run_genetic_algorithm(
        model_inputs=get_inputs('0553'),
    )


if __name__ == "__main__":
    _main()
