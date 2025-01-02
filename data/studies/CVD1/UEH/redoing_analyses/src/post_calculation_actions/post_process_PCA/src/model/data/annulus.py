# Internal imports
from utils.logger import get_logger
from utils.orcaflex import OrcaflexModel, OrcFxAPIType
from .shared_types import ModelData
from shared_types import (
    ConfigurationNumber,
    AnnulusCondition,
    AnalysisType,
    LineManufacturer,
    LineType,
)


logger = get_logger(name=__name__)

POSSIBLE_LINE_TYPES = [
    'AN_Line',
    'AN_Line&BR',
    'AN_Connector',
    'PO_Line',
    'PO_Line&BR',
    'PO_Connector',
]


def adjust_annulus_condition(
    model_data: ModelData,
    annulus_condition: AnnulusCondition,
) -> None:
    logger.info(f'Adjusting model to {annulus_condition} annulus condition')

    # Setting Bending Restrictor Line Type object to corresponding annulus bending stiffness object
    br_section_line_type = [
        line_type
        for line_type in model_data['line_types']
        if line_type['section'] == 'BendingRestrictor'
    ][0]  # We expect only one bending restrictor line type

    # Bending Restrictor Section
    br_section_bending_stiffness_data = [
        bending_stiffness_data
        for bending_stiffness_data in model_data['bending_stiffness']
        if bending_stiffness_data['section'] == 'BendingRestrictor'
    ]

    br_section_flooded_annulus_bending_stiffness_data = [
        bending_stiffness_data
        for bending_stiffness_data in br_section_bending_stiffness_data
        if bending_stiffness_data['bending_stiffness_obj'].Name.endswith(
            'FloAnnulus&BR'
        )
    ][0]  # We expect only one flooded annulus bending stiffness data

    br_section_dry_annulus_bending_stiffness_data = [
        bending_stiffness_data
        for bending_stiffness_data in br_section_bending_stiffness_data
        if bending_stiffness_data['bending_stiffness_obj'].Name.endswith(
            'DryAnnulus&BR'
        )
    ][0]  # We expect only one dry annulus bending stiffness data

    bending_stiffness_obj_name = (
        br_section_dry_annulus_bending_stiffness_data[
            'bending_stiffness_obj'
        ].Name
        if annulus_condition == 'Dry'
        else br_section_flooded_annulus_bending_stiffness_data[
            'bending_stiffness_obj'
        ].Name
    )
    br_section_line_type['line_type_object'].EIx = bending_stiffness_obj_name

    line_section_line_types = [
        line_type
        for line_type in model_data['line_types']
        if line_type['section'] == 'Line'
    ]  # Currently there's only one, but it makes sense to expect more than one type of line section

    # Line Section
    line_section_bending_stiffness_data = [
        bending_stiffness_data
        for bending_stiffness_data in model_data['bending_stiffness']
        if bending_stiffness_data['section'] == 'Line'
    ]
    flooded_annulus_bending_stiffness_data = [
        bending_stiffness_data
        for bending_stiffness_data in line_section_bending_stiffness_data
        if bending_stiffness_data['bending_stiffness_obj'].Name.endswith(
            'FloAnnulus'
        )
    ][0]  # We expect only one flooded annulus bending stiffness data
    dry_annulus_bending_stiffness_data = [
        bending_stiffness_data
        for bending_stiffness_data in line_section_bending_stiffness_data
        if bending_stiffness_data['bending_stiffness_obj'].Name.endswith(
            'DryAnnulus'
        )
    ][0]  # We expect only one dry annulus bending stiffness data

    # Setting Line Section Line Type objects to corresponding annulus bending stiffness objects
    for line_section_line_type in line_section_line_types:
        bending_stiffness_obj_name = (
            dry_annulus_bending_stiffness_data['bending_stiffness_obj'].Name
            if annulus_condition == 'Dry'
            else flooded_annulus_bending_stiffness_data[
                'bending_stiffness_obj'
            ].Name
        )

        line_section_line_type[
            'line_type_object'
        ].EIx = bending_stiffness_obj_name


def get_model_annulus_condition(
    model: OrcaflexModel,
    OrcFxAPI: OrcFxAPIType,
) -> AnnulusCondition:
    # TODO: we don't check if the line, bending restrictor and connector line types
    # are coherent (meaning they are all dry or flooded). We should somehow do that

    line_type_objects_to_check = [
        obj
        for obj in model.objects
        if obj.type == OrcFxAPI.ObjectType.LineType
        and obj.Name in POSSIBLE_LINE_TYPES
    ]

    for line_type_obj in line_type_objects_to_check:
        EIx = line_type_obj.EIx
        if type(EIx) != str:
            continue

        if 'dry' in EIx.lower():
            return 'Dry'

        if 'flo' in EIx.lower():
            return 'Flooded'

        # This is unexpected. Should we raise an error here?
        continue

    # This may also be an error, so it would be nice to somehow check for them
    return None


def get_annulus_condition(
    config_number: ConfigurationNumber,
    analysis_type: AnalysisType,
    line_manufacturer: LineManufacturer,
    line_type: LineType,
) -> AnnulusCondition:
    if line_type == 'UEH':
        return None

    conf1_condition = 'Flooded' if line_manufacturer == 'Wellstream' else 'Dry'
    opposite_of_conf1_condition = (
        'Dry' if conf1_condition == 'Flooded' else 'Flooded'
    )

    error_message = (
        f'Invalid configuration number for {analysis_type}: {config_number}'
    )

    if analysis_type == 'CVD1a':
        if config_number == 1:
            return conf1_condition

        elif config_number == 2:
            return opposite_of_conf1_condition

        else:
            raise ValueError(error_message)

    elif analysis_type == 'CVD2a':
        if config_number == 1:
            return conf1_condition

        elif config_number == 2:
            return conf1_condition

        elif config_number == 3:
            return opposite_of_conf1_condition

        else:
            raise ValueError(error_message)

    else:
        raise ValueError(f'Unexpected analysis type: {analysis_type}')
