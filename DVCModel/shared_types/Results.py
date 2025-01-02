# External imports
from typing import TypedDict, Union, TYPE_CHECKING

# Internal imports
from .shared import Number

if TYPE_CHECKING:
    # Avoid circular imports
    from ..results.orcaflex_results import (
        ExtractedRangeGraphResult,
        ExtractedTimeHistoryResult,
    )


class VCMEnvelopeResults(TypedDict):
    bending_moment: Number
    shear_force: Number
    tension_force: Number


class ExtractedOrcaflexResults(TypedDict):
    line_x_rg: 'ExtractedRangeGraphResult'
    line_z_rg: 'ExtractedRangeGraphResult'
    line_vertical_seabed_clearance_rg: 'ExtractedRangeGraphResult'
    line_curvature_rg: 'ExtractedRangeGraphResult'
    bending_restrictor_bending_moment_rg: Union[
        'ExtractedRangeGraphResult', None
    ]
    bending_restrictor_shear_force_rg: Union['ExtractedRangeGraphResult', None]
    vcm_flange_bending_moment_th: 'ExtractedTimeHistoryResult'
    vcm_flange_shear_force_th: 'ExtractedTimeHistoryResult'
    vcm_flange_tension_force_th: 'ExtractedTimeHistoryResult'


class Results(TypedDict):
    line_minimum_bending_radius: Number
    line_min_vertical_seabed_clearance: Number
    vcm_rotation_2: Number
    vcm_envelope: VCMEnvelopeResults
    bending_restrictor_max_shear_force: Union[Number, None]
    bending_restrictor_max_bending_moment: Union[Number, None]
    orcaflex: ExtractedOrcaflexResults
