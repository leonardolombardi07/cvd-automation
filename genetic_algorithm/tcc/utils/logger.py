# External imports
from datetime import datetime
import logging
import os

# Internal imports
from logger import ParallelLoggerManager


NOW = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
LOG_FILES_DIRPATH = f'logs\\ga_run_{NOW}'
os.makedirs(
    name=LOG_FILES_DIRPATH,
    exist_ok=True,
)

GENETIC_ALGORITHM_LOGGER_NAME = 'genetic_algorithm'


def get_model_logger():
    return ParallelLoggerManager(
        log_files_dirpath=LOG_FILES_DIRPATH,
    )


def get_genetic_algorithm_logger():
    ga_logger = logging.getLogger(
        name=GENETIC_ALGORITHM_LOGGER_NAME,
    )

    filepath = f'{LOG_FILES_DIRPATH}\\{GENETIC_ALGORITHM_LOGGER_NAME}.log'

    file_handler = logging.FileHandler(
        filename=filepath,
        mode='w',
    )
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(levelname)s - %(message)s',
    )

    file_handler.setFormatter(formatter)

    ga_logger.addHandler(
        hdlr=file_handler,
    )
    return ga_logger
