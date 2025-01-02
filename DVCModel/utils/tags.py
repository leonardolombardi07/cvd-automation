

# External imports
import OrcFxAPI  # type: ignore
import json

# Internal imports
from ..shared_types import Inputs, Results


INPUTS_TAG_NAME = 'inputs'
STATIC_RESULTS_TAG_NAME = 'static_results'


def set_inputs_tag(model: OrcFxAPI.Model, inputs: Inputs):
    try:
        model.general.tags[INPUTS_TAG_NAME] = json.dumps(  # type: ignore
            inputs
        )

    except Exception as e:
        raise e


def try_to_get_inputs_from_tag(model: OrcFxAPI.Model) -> Inputs:
    try:
        inputs = json.loads(
            model.general.tags[INPUTS_TAG_NAME]  # type: ignore
        )
        return inputs

    except Exception as e:
        raise ValueError(
            'Could not get inputs tag from model',
            f'Expected model.general.tags to have a tag named {INPUTS_TAG_NAME}',
            e.__str__(),
        )


def set_static_results_tag(model: OrcFxAPI.Model, results: Results):
    try:
        model.general.tags[STATIC_RESULTS_TAG_NAME] = json.dumps(  # type: ignore
            results
        )

    except Exception as e:
        raise e


def try_to_get_static_results_from_tag(model: OrcFxAPI.Model) -> Results:
    try:

        tag_val = model.general.tags[  # type: ignore
            STATIC_RESULTS_TAG_NAME
        ]
        static_results = json.loads(
            tag_val  # type: ignore
        )
        return static_results

    except Exception as e:
        raise ValueError(
            'Could not get static results tag from model',
            f'Expected model.general.tags to have a tag named {STATIC_RESULTS_TAG_NAME}',
            e.__str__(),
        )
