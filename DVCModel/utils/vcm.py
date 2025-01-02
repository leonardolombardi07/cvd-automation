# External imports
import OrcFxAPI  # type: ignore
from typing import cast, TypedDict
import logging

# Internal imports
from .line import get_line
from .analysis_type import get_analysis_type
from .humpback import safe_get_humpback_link
from .adjust_length import adjust_length

logger = logging.getLogger(name=__name__)


def get_vcm(model: OrcFxAPI.Model):
    return model['VCM']


def get_vcm_link(model: OrcFxAPI.Model):
    return model['VCMLink']


def get_VCM_flange_position(model: OrcFxAPI.Model):
    line = get_line(model=model)

    def get_position_result(varName: str):
        oe = _get_vcm_flange_end_as_object_extra(model=model)

        return cast(
            float,
            line.StaticResult(varName, oe)  # type: ignore
        )

    return (
        get_position_result('X'),
        get_position_result('Y'),
        get_position_result('Z')
    )


AdjustVCMA0Output = TypedDict('AdjustVCMA0Output', {
    'new_length': float,
})


def adjust_VCM_A0(
    model: OrcFxAPI.Model,
    expected_VCM_A0: float
) -> AdjustVCMA0Output:

    vcm_link = get_vcm_link(model=model)
    humpback_link = safe_get_humpback_link(model=model)
    line = get_line(model=model)
    analysis_type = get_analysis_type(model=model)

    current_VCM_A0: float = model.environment.WaterDepth + \
        get_VCM_flange_position(
            model=model
        )[2]

    diff = current_VCM_A0 - expected_VCM_A0
    logger.debug(f'''Current VCM A0: {current_VCM_A0}m
                        Expected VCM A0: {expected_VCM_A0}m
                        VCM A0' difference: {diff}m''')

    old_unstretched_length = vcm_link.UnstretchedLength
    new_unstretched_length = old_unstretched_length + diff
    vcm_link.UnstretchedLength = new_unstretched_length
    logger.debug(
        f'VCM link unstretched length adjusted from {old_unstretched_length}m to {new_unstretched_length}m')

    # It is desired to adjust the Line/Humpback Link length to try to keep the VCM angle constant
    # This changes the line seabed vertical clearance though
    if analysis_type == "CVD2a" and humpback_link is not None:
        old_length = humpback_link.UnstretchedLength
        variant = 'humpback link'
    else:
        old_length = line.CumulativeLength[-1]
        variant = 'line'

    new_length = old_length + diff
    adjust_length(
        model=model,
        new_length=new_length
    )
    logger.debug(
        f'{variant} length adjusted from {old_length}m to {new_length}m')

    return {
        'new_length': new_length,
    }


def _get_vcm_flange_end_as_object_extra(
    model: OrcFxAPI.Model,
):
    analysis_type = get_analysis_type(model=model)
    return OrcFxAPI.oeEndB if analysis_type == 'CVD1a' else OrcFxAPI.oeEndA
