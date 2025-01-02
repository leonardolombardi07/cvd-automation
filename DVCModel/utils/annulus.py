# External imports
import OrcFxAPI  # type: ignore
import logging

# Internal imports
from ..shared_types import (
    ConfigurationNumber,
    AnnulusCondition,
    AnalysisType,
    LineManufacturer,
    LineType,
)
from .line_type import get_line_types
from .line import get_line_type, get_line
from .bending_stiffness import get_bending_stiffness_data


logger = logging.getLogger(name=__name__)


def adjust_annulus_condition(
    model: OrcFxAPI.Model,
    annulus_condition: AnnulusCondition,
) -> None:
    # TODO: should we also adjust adapter section?

    logger.info(f'Adjusting model to {annulus_condition} annulus condition')

    line = get_line(
        model=model,
    )
    line_type = get_line_type(
        line=line,
    )

    if line_type == 'UEH':
        logger.info(
            'UEH line type detected. Skipping annulus condition adjustment'
        )
        return

    line_types = get_line_types(
        model=model,
        line_type=line_type,
    )
    bending_stiffness_data = get_bending_stiffness_data(
        model=model,
        line_type=line_type,
    )

    line_section_line_types = [
        line_type for line_type in line_types if line_type['section'] == 'Line'
    ]  # Currently there's only one, but it makes sense to expect more than one type of line section

    # Line Section
    line_section_bending_stiffness_data = [
        bending_stiffness_item
        for bending_stiffness_item in bending_stiffness_data
        if bending_stiffness_item['section'] == 'Line'
    ]
    flooded_annulus_bending_stiffness_data = [
        bending_stiffness_item
        for bending_stiffness_item in line_section_bending_stiffness_data
        if 'Flo' in bending_stiffness_item['bending_stiffness_obj'].Name
    ][0]  # We expect only one flooded annulus bending stiffness data
    dry_annulus_bending_stiffness_data = [
        bending_stiffness_item
        for bending_stiffness_item in line_section_bending_stiffness_data
        if 'Dry' in bending_stiffness_item['bending_stiffness_obj'].Name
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

    try:  # Maybe there's no bending restrictor section
        # Setting Bending Restrictor Line Type object to corresponding annulus bending stiffness object
        br_section_line_type = [
            line_type
            for line_type in line_types
            if line_type['section'] == 'BendingRestrictor'
        ][0]  # We expect only one bending restrictor line type

        # Bending Restrictor Section
        br_section_bending_stiffness_data = [
            bending_stiffness_item
            for bending_stiffness_item in bending_stiffness_data
            if bending_stiffness_item['section'] == 'BendingRestrictor'
        ]

        br_section_flooded_annulus_bending_stiffness_data = [
            bending_stiffness_item
            for bending_stiffness_item in br_section_bending_stiffness_data
            if bending_stiffness_item['bending_stiffness_obj'].Name.endswith(
                'FloAnnulus&BR'
            )
        ][0]  # We expect only one flooded annulus bending stiffness data

        br_section_dry_annulus_bending_stiffness_data = [
            bending_stiffness_item
            for bending_stiffness_item in br_section_bending_stiffness_data
            if bending_stiffness_item['bending_stiffness_obj'].Name.endswith(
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
        br_section_line_type[
            'line_type_object'
        ].EIx = bending_stiffness_obj_name

    except Exception as e:
        logger.error(f'Error while adjusting bending restrictor section: {e}')


def get_annulus_condition(
    model: OrcFxAPI.Model,
) -> AnnulusCondition:
    line = get_line(
        model=model,
    )
    line_type = get_line_type(
        line=line,
    )
    if line_type == 'UEH':
        return None

    line_types = get_line_types(
        model=model,
        line_type=line_type,
    )
    line_section_line_type = [
        line_type for line_type in line_types if line_type['section'] == 'Line'
    ][0]

    line_type_obj = line_section_line_type['line_type_object']

    if 'Flo' in line_type_obj.EIx:
        return 'Flooded'

    elif 'Dry' in line_type_obj.EIx:
        return 'Dry'

    else:
        # We expect the bending stiffness object to have 'Flo' or 'Dry' in its name
        raise ValueError(
            f'Unexpected bending stiffness object name: {line_type_obj.EIx}'
        )


def get_annulus_condition_for_config(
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
