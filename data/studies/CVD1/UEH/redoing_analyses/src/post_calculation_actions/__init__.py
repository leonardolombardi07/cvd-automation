# External imports
from typing import TypedDict, Literal, List
from OrcFxAPI import Model  # type: ignore

# Internal imports
from post_calculation_actions.adjust_static_model_PCA import (
    ADJUST_STATIC_MODEL_PCA_AS_STR,
)
from post_calculation_actions.post_process_PCA import POSTPROCESSING_PCA_AS_STR


EmbeddablePostCalculationAction = TypedDict(
    'EmbeddablePostCalculationAction',
    {
        'Name': str,
        'RunAfterStatics': Literal['Yes', 'No'],
        'RunAfterDynamics': Literal['Yes', 'No'],
        'PostCalculationActionScript': str,
    },
)


EMBEDDABLE_POST_CALCULATION_ACTIONS: List[EmbeddablePostCalculationAction] = [
    {
        'Name': 'Adjust Static Model',
        'RunAfterStatics': 'Yes',
        'RunAfterDynamics': 'No',
        'PostCalculationActionScript': ADJUST_STATIC_MODEL_PCA_AS_STR,
    },
    {
        'Name': 'Post Process',
        'RunAfterStatics': 'Yes',
        'RunAfterDynamics': 'Yes',
        'PostCalculationActionScript': POSTPROCESSING_PCA_AS_STR,
    },
]


def embed_post_calculation_actions(model: Model):
    general = model.general

    # First we create the Post Calculation Actions
    general.NumberOfPostCalculationActions = len(
        EMBEDDABLE_POST_CALCULATION_ACTIONS
    )
    for i, pca in enumerate(EMBEDDABLE_POST_CALCULATION_ACTIONS):
        general.PostCalculationActionName[i] = pca['Name']

    # Then we can modify them
    for i, pca in enumerate(EMBEDDABLE_POST_CALCULATION_ACTIONS):
        # Select PCA by name
        general.SelectedPostCalculationAction = pca['Name']

        general.PostCalculationActionRunAfterStatics = pca['RunAfterStatics']
        general.PostCalculationActionRunAfterDynamics = pca['RunAfterDynamics']
        # general.PostCalculationActionType = 'In-process Python' # Assume this works
        general.PostCalculationActionScriptFileSource = 'Embedded'
        # general.PostCalculationActionPythonVersion = 'Python3'  # Assume Python 3
        general.PostCalculationActionScript = pca['PostCalculationActionScript']
