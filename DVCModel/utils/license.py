# External imports
import OrcFxAPI  # type: ignore
import logging
import time


logger = logging.getLogger(name=__name__)


def register_license_not_found_handler(
    max_retries: int,
    seconds_between_retries: int,
):
    logger.debug('Registering license not found handler...')
    logger.debug(f'Max retries: {max_retries}')
    logger.debug(f'Seconds between retries: {seconds_between_retries}')

    attempts = 0

    def _license_not_found_handler(action: int) -> bool:
        nonlocal attempts

        KEEP_RETRYING_OR_FINISH = True
        GIVE_UP_AND_RAISE_ERROR = False

        if action == OrcFxAPI.lrBegin:
            # first call from the API, set initial retry count.
            time.sleep(seconds_between_retries)  # wait a bit
            attempts = 1
            return True

        # Subsequent retry calls land here. Choose to continue retrying or give up
        elif action == OrcFxAPI.lrContinue:
            if attempts > max_retries:
                # Stop retrying, an error will now be raised by the API.
                return GIVE_UP_AND_RAISE_ERROR

            else:
                time.sleep(seconds_between_retries)  # wait a bit
                attempts += 1
                logger.info(
                    f'Attempting to reconnect to OrcFxAPI. Attempt {attempts} of {max_retries}...'
                )
                return KEEP_RETRYING_OR_FINISH

        elif action == OrcFxAPI.lrEnd:
            # This action occurs after retry attempts are stopped (successfully or not).

            # Reset attempts to 0, as we could run into license issues again
            attempts = 0
            return KEEP_RETRYING_OR_FINISH

        else:
            # This should never happen
            return KEEP_RETRYING_OR_FINISH

    OrcFxAPI.RegisterLicenceNotFoundHandler(  # type: ignore
        handler=_license_not_found_handler,
    )
