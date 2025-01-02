# Internal imports
from shared_types import PostCalculationActionInfo
from model.data import get_model_data
from postprocessing import (
    validate_model,
    get_validations_as_human_readable_message,
)
from validation_criteria import get_validation_criteria


def Execute(info: PostCalculationActionInfo) -> None:
    """
    For an Orcaflex Post Calculation Action, the docs say:
    "The script must define a function named Execute which receives a single parameter."

    See:
    https://www.orcina.com/webhelp/OrcaFlex/Content/html/Generaldata,Postcalculationactions.htm
    """

    """
    Reason of type ignore below: OrcFxAPI is implicitly imported by OrcaFlex.
    The docs say:
    "[...] you must not explicitly import the OrcFxAPI module in post calculation action code. 
    This import is performed automatically by the host OrcaFlex process"
    """
    model_data = get_model_data(
        model=info.model,
        OrcFxAPI=OrcFxAPI,  # type: ignore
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
