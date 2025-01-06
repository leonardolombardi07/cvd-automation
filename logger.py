# External imports
import os
import threading
import logging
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
        root_logger.setLevel(logging.DEBUG)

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
            filename = current_id

        handler = logging.FileHandler(
            filename=os.path.join(
                self.log_files_dirpath,
                f'{filename}',
            ),
        )

        handler.setFormatter(
            fmt=logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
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
