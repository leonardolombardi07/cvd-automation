# External imports
import OrcFxAPI  # type: ignore

# Internal imports
from ..shared_types import AnalysisType
from .humpback import safe_get_humpback_link


def get_analysis_type(
    model: OrcFxAPI.Model
) -> AnalysisType:
    humpback_link = safe_get_humpback_link(model=model)

    if humpback_link is None:
        return 'CVD1a'

    else:
        return 'CVD2a'
