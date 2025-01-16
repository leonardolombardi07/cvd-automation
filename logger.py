# External imports
import os
import threading
import logging
import time
from typing import Callable, Dict, Union


class ParallelLoggerManager:
    """Manages logging configuration for parallel execution environments
    (i.e multiprocessing, multithreading)."""

    def __init__(
        self,
        log_files_dirpath: str,
    ):
        self.log_files_dirpath = log_files_dirpath
        os.makedirs(self.log_files_dirpath, exist_ok=True)

        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)

        # Store handlers per process/thread
        self._handlers: Dict[
            str,
            logging.Handler,
        ] = {}

    def start_logging(
        self,
        filename: Union[str, None] = None,
    ) -> Callable[[], None]:
        current_id = self._get_current_id()
        if filename is None:
            filename = f'{current_id}.log'

        filepath = os.path.join(
            self.log_files_dirpath,
            f'{filename}',
        )
        os.makedirs(
            os.path.dirname(filepath),
            exist_ok=True,
        )

        handler = logging.FileHandler(
            filename=filepath,
            mode='w',
        )

        handler.setFormatter(
            fmt=RelativeTimeFormatter(
                start_time=time.time(),
            ),
        )

        self._handlers[current_id] = handler

        # Add handler to root logger
        logging.getLogger().addHandler(handler)

        def cleanup():
            """Remove and cleanup the file handler."""
            if current_id in self._handlers:
                handler = self._handlers.pop(current_id)
                logging.getLogger().removeHandler(handler)
                handler.close()

        return cleanup

    @staticmethod
    def _get_current_id() -> str:
        """Get unique identifier for current process/thread."""
        return f'p{os.getpid()}_t{threading.get_ident()}'


class RelativeTimeFormatter(logging.Formatter):
    """Custom formatter to log elapsed time since logger creation."""

    def __init__(self, start_time: float):
        super().__init__()
        self.start_time = start_time

    def format(self, record: logging.LogRecord) -> str:
        elapsed_time = time.time() - self.start_time
        relative_time = f'{int(elapsed_time)}s'
        return f'{relative_time} - {record.getMessage()}'
