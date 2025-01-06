# Internal imports
from utils.orcaflex import OrcaflexModel, OrcFxAPIType


def get_period_to_validate_dynamic_model(
    model: OrcaflexModel, OrcFxAPI: OrcFxAPIType
):
    if model.simulationComplete:
        return OrcFxAPI.PeriodNum.WholeSimulation

    simulation = model.simulationTimeStatus
    return OrcFxAPI.SpecifiedPeriod(
        FromTime=simulation.StartTime,
        ToTime=simulation.CurrentTime,
    )
