# External imports
import os
import json
from typing import List, Literal
from pydantic import TypeAdapter

# Internal imports
from DVCModel import Inputs


DIR_PATH_OF_THIS_FILE = os.path.dirname(__file__)

AnalysisId = Literal[
    # LLO: wish there was a better way to infer this type
    '0361',
    '0393',
    '0425',
    '0432',
    '0512',
    '0523',
    '0529',
    '0553',
    '0563',
    '0567',
    '0575',
    '0606',
    '0614',
    '0662',
    '0679',
    '0692',
    '0694',
    '0713',
    '0748',
    '0752',
    '0770',
]

ALL_ANALYSIS_IDS: List[AnalysisId] = [
    '0361',
    '0393',
    '0425',
    '0432',
    '0512',
    '0523',
    '0529',
    '0553',
    '0563',
    '0567',
    '0575',
    '0606',
    '0614',
    '0662',
    '0679',
    '0692',
    '0694',
    '0713',
    '0748',
    '0752',
    '0770',
]


def get_inputs(id: AnalysisId) -> Inputs:
    # Search .json that containts the id
    for filename in os.listdir(DIR_PATH_OF_THIS_FILE):
        if not filename.endswith('.json'):
            continue

        if id not in filename:
            continue

        filepath = os.path.join(DIR_PATH_OF_THIS_FILE, filename)
        with open(filepath, 'r') as f:
            maybe_inputs = json.load(f)
            return _get_validated_inputs(maybe_inputs)

    raise ValueError(f'Inputs for analysis id "{id}" not found')


def _get_validated_inputs(inputs: Inputs) -> Inputs:
    return TypeAdapter(Inputs).validate_python(inputs)
