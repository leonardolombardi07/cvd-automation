# Reexports
from .extract_inputs import extract_inputs_from_workbook  # type: ignore

# External imports
import os
import json
import xlwings as xw  # type: ignore
from typing import cast
import logging

# Internal imports
from ..json_data import create_base_model_from_json_data, JSONData
from ...utils import set_inputs_tag


CREATE_JSON_MACRO_NAME = 'Create_Json_File'

logger = logging.getLogger(name=__name__)


def create_base_model_from_workbook(
    workbook_absolute_path: str,
):
    json_data = _get_json_data_from_workbook(
        workbook_absolute_path=workbook_absolute_path,
    )
    model = create_base_model_from_json_data(
        json_data=json_data,
    )
    set_inputs_tag(
        model=model,
        inputs=extract_inputs_from_workbook(
            workbook_absolute_path=workbook_absolute_path,
        ),
    )

    return model


def _get_json_data_from_workbook(
    workbook_absolute_path: str,
) -> JSONData:
    logger.info('Getting data from workbook...')

    with xw.App(visible=True) as app:
        try:
            wb = cast(
                xw.Book,
                app.books[workbook_absolute_path]
            )
        except KeyError:
            wb = xw.Book(workbook_absolute_path)

        create_json_macro = wb.macro(  # type: ignore
            name=CREATE_JSON_MACRO_NAME)
        create_json_macro()

    return _get_json_data_from_from_workbook_folder(
        working_folder=os.path.dirname(workbook_absolute_path),
    )


def _get_json_data_from_from_workbook_folder(
    working_folder: str,
) -> JSONData:
    json_files = [
        file
        for file in os.listdir(working_folder)
        if file.endswith('.json')
    ]

    def _get_data():
        data_filename = [
            file for file in json_files
            if 'BSPP' not in file
        ][0]
        with open(f'{working_folder}\\{data_filename}', 'r') as file:
            return json.load(file)

    def _get_bs_data():
        bs_data_filename = [
            file for file in json_files
            if 'BSPP' in file
        ][0]
        with open(f'{working_folder}\\{bs_data_filename}', 'r') as file:
            return json.load(file)

    return {
        'data': _get_data(),
        'bs_data': _get_bs_data(),
    }
