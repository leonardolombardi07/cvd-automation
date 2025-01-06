# External imports
from typing import Any, Union


class PostCalculationActionInfo:
    """
    This is the single parameter that the Execute function of a Post Calculation Action receives.
    By convention, this parameter is named info.

    See:
    https://www.orcina.com/webhelp/OrcaFlex/Content/html/Generaldata,Postcalculationactions.htm
    """

    model: Any
    """The model object that is passed to the action."""

    modelFileName: str
    """Absolute path of the simulation file
    Example: C:\\Users\\S7U04466\\OneDrive - Subsea7\\Desktop\\Learning\\Development\\CVD PCA\\data\\CVD1 UEH [0713]\\CA-ANA-CVD1-550T-0713_CVD1a_C1_pos1.sim"""

    modelDirectory: str
    """Simply the name of the directory that contains modelFileName.
    Example: C:\\Users\\user\\Documents\\OrcaFlex\\Projects\\cvd_postprocess_PCA"""

    params: Union[str, None]
    """Text which is passed to the action.
    Expected format is:
    "output_success_validations_to_orcaflex_console={bool},json_relative_directory={str}"
    Example: "output_success_validations_to_orcaflex_console=True,json_relative_directory=results"
    """

    def __init__(
        self,
        model: Any,
        modelFileName: str,
        modelDirectory: str,
        params: Union[str, None],
    ):
        self.model = model
        self.modelFileName = modelFileName
        self.modelDirectory = modelDirectory
        self.params = params
