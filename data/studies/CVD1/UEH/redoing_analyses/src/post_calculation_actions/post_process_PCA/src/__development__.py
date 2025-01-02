# External imports
import OrcFxAPI  # type: ignore

# Internal imports
from shared_types import PostCalculationActionInfo
from model.data import get_model_data
from postprocessing import (
    validate_model,
    get_validations_as_human_readable_message,
)
from validation_criteria import get_validation_criteria


# This is where the Excel file should be
MODEL_DIRECTORY = r'C:\software\Create CVD Model'

# Absolute path to the model file
MODEL_FILENAME = (
    f"{MODEL_DIRECTORY}\\CA-ANA-CVD2-550T-0784_CVD2a_C1_pos1{'.sim'}"
)


def _test():
    info = PostCalculationActionInfo(
        model=OrcFxAPI.Model(MODEL_FILENAME),
        modelDirectory=MODEL_DIRECTORY,
        modelFileName=MODEL_FILENAME,
        params=None,
    )

    model_data = get_model_data(
        model=info.model,
        OrcFxAPI=OrcFxAPI,
    )

    validations = validate_model(
        model_data=model_data,
        criteria=get_validation_criteria(model_data=model_data),
    )

    raise Exception(
        get_validations_as_human_readable_message(
            validations=validations,
            options={
                'get_failed_validations': True,
                'get_successful_validations': False,
            },
        )
    ) from None


if __name__ == '__main__':
    _test()
