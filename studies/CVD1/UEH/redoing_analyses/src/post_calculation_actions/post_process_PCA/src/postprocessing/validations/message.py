# External imports
from typing import List, Any, TypedDict

# Internal imports
from .shared_types import Validation, ValidationLimit, Unit, ValidationName


GetValidationsAsMessageOptions = TypedDict(
    'GetValidationsAsMessageOptions',
    {
        'get_failed_validations': bool,
        'get_successful_validations': bool,
    },
)

DEFAULT_GET_VALIDATIONS_AS_MESSAGE_OPTIONS: GetValidationsAsMessageOptions = {
    'get_failed_validations': True,
    'get_successful_validations': False,
}


def get_validations_as_human_readable_message(
    validations: List[Validation],
    options: GetValidationsAsMessageOptions = DEFAULT_GET_VALIDATIONS_AS_MESSAGE_OPTIONS,
) -> str:
    if (
        not options['get_failed_validations']
        and not options['get_successful_validations']
    ):
        return ''

    def _get_failed_validations_message():
        failed_validations = [
            validation
            for validation in validations
            if not validation['is_valid']
        ]

        failed_validations_as_str = '\n\n'.join(
            [
                _get_human_readable_validation(validation)
                for validation in failed_validations
            ]
        )

        if len(failed_validations) == 0:
            return """\n
                    SUCCESS! 
                    All validations passed.
                    """
        else:
            return f'\n\n{len(failed_validations)} validations failed.\n\n{failed_validations_as_str}'

    def _get_successful_validations_message():
        success_validations = [
            validation for validation in validations if validation['is_valid']
        ]

        success_validations_as_str = '\n\n'.join(
            [
                _get_human_readable_validation(validation)
                for validation in success_validations
            ]
        )

        if len(success_validations) == 0:
            return """\n
                    No validations passed."""
        else:
            return f'\n\n{len(success_validations)} validations passed.\n\n{success_validations_as_str}'

    if (
        options['get_failed_validations']
        and options['get_successful_validations']
    ):
        return f'{_get_failed_validations_message()}\n\n{_get_successful_validations_message()}'

    if options['get_successful_validations']:
        return _get_successful_validations_message()

    return _get_failed_validations_message()


def _get_value_considering_unit(v: Any, unit: Unit):
    if unit is not None:
        return f'{v} {unit}'

    return str(v)


def _get_limit_human_readable_message(v: ValidationLimit, unit: Unit) -> str:
    if v is None:
        return 'None'
    else:
        return _get_value_considering_unit(v, unit)


def _get_human_readable_validation(v: Validation):
    validation_name = _get_human_readable_validation_name(v['name'])

    value_considering_unit = _get_value_considering_unit(v['value'], v['unit'])  # type: ignore
    value_message = f'The value is {value_considering_unit}.'

    valid_or_not_message = (
        f"The value is {'valid' if v['is_valid'] else 'not valid'}."
    )

    if v['type'] == 'range':
        lower_limit = _get_limit_human_readable_message(
            v['lower_limit'], v['unit']
        )  # type: ignore
        lower_limit_message = f'The lower limit is {lower_limit}.'

        upper_limit = _get_limit_human_readable_message(
            v['upper_limit'], v['unit']
        )  # type: ignore
        upper_limit_message = f'The upper limit is {upper_limit}.'

        return f"""{validation_name}
        {value_message}
        {lower_limit_message}
        {upper_limit_message}
        {valid_or_not_message}"""

    expected_value = _get_value_considering_unit(v['expected_value'], v['unit'])  # type: ignore
    expected_value_message = f'The expected value is {expected_value}.'
    tolerance_message = f"The tolerance is {v['tolerance']}."  # type: ignore

    return f"""{validation_name}
    {value_message}
    {expected_value_message}
    {tolerance_message}
    {valid_or_not_message}"""


def _get_human_readable_validation_name(validation_name: ValidationName) -> str:
    human_readable_name = validation_name.replace('_', ' ').title()

    if 'Vcm' in human_readable_name:
        human_readable_name = human_readable_name.replace('Vcm', 'VCM')

    if 'eqsb' in human_readable_name:
        human_readable_name = human_readable_name.replace('eqsb', 'EQSB')

    if 'mbr' in human_readable_name:
        human_readable_name = human_readable_name.replace('mbr', 'MBR')

    return human_readable_name
