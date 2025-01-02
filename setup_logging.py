# External imports
import logging
import multiprocessing
from datetime import datetime
from pathlib import Path


def setup_logging(
    base_log_dir: str = 'logs',
    log_level: int = logging.DEBUG,
    log_format: str = '%(asctime)s - %(processName)s - %(name)s - %(levelname)s - %(message)s',
) -> None:
    """
    Configure logging for the entire application.
    Should be called once at the start of each process.
    """

    # Create logs directory if it doesn't exist
    log_dir = Path(base_log_dir)
    log_dir.mkdir(exist_ok=True)

    # Create a unique log file for this process
    process_name = multiprocessing.current_process().name
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = log_dir / f'dvc_model_{process_name}_{timestamp}.log'

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # Remove any existing handlers
    root_logger.handlers.clear()

    # Create handlers
    file_handler = logging.FileHandler(log_file)
    console_handler = logging.StreamHandler()

    # Set format for handlers
    formatter = logging.Formatter(log_format)
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    # Add handlers to root logger
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
