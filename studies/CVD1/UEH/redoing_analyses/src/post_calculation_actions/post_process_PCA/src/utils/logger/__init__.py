# External imports
import logging as _logging


# TODO: do not use the root logger, to avoid logging third-party libraries logs

_logging.basicConfig(
    level=_logging.DEBUG,
    format='%(asctime)s %(levelname)-8s %(message)s',
    datefmt='%m-%d %H:%M',
    # filename='post_process_PCA.log',
    # filemode='w'
)

_console_handler = _logging.StreamHandler()
_console_handler.setLevel(_logging.DEBUG)
_console_handler.setFormatter(
    fmt=_logging.Formatter(
        '%(asctime)s %(name)-12s %(levelname)-8s %(message)s'
    )
)
_logging.getLogger('').addHandler(_console_handler)


def get_logger(name: str) -> _logging.Logger:
    return _logging.getLogger(name)


logger = _logging.getLogger(name='CVD AUTOMATION')
