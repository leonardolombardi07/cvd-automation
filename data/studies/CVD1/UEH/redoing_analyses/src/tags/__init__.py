# External imports
from typing import cast, Any, Literal, TypedDict
import xlwings as xw  # type: ignore
from OrcFxAPI import Model  # type: ignore

# Internal imports
from .ParsedGeneralModelTags import ParsedModelGeneralTags

LineType = Literal['PO', 'AN', 'UEH']


def create_tags(model: Model, workbook_path: str):
    tags = get_tags_from_workbook(workbook_path=workbook_path)
    for key in tags:
        model.general.tags[key] = str(tags[key])  # type: ignore


def get_tags_from_workbook(workbook_path: str) -> ParsedModelGeneralTags:
    analysis_workbook = _get_analysis_workbook(workbook_path=workbook_path)

    input_sheet = cast(xw.Sheet, analysis_workbook.sheets['INPUT'])
    cvd2_loads_sheet = cast(xw.Sheet, analysis_workbook.sheets['CVD2A_LOADS'])

    input_sht_v = _create_less_verbose_get_value(input_sheet)
    line_type = _get_excel_line_type_name(input_sheet)

    return {
        # VCM
        'Maximum VCM Rotation Angle (deg)': 0.5,
        'Maximum VCM Flange Tension Force (kN)': input_sht_v('D37'),
        'Maximum VCM Flange Shear Force (kN)': input_sht_v('D38'),
        'Maximum VCM Flange Bending Moment (kN.m)': input_sht_v('D39'),
        # Line
        'Line Minimum Bending Radius (m)': input_sht_v(f'{line_type}_MBR'),
        'Minimum Line Vertical Seabed Clearance (m)': 0.5,
        'Line Manufacturer': input_sht_v(f'{line_type}_Manufacturer'),
        # Seabed
        'VCM A0 (m)': input_sht_v('MCV_A0') / 1000,
        'VCM A45 (m)': input_sht_v('MCV_A45') / 1000,
        'VCM A810 (m)': input_sht_v('MCV_A810') / 1000,
        'VCM A12 (m)': input_sht_v('MCV_A12') / 1000,
        # Bending Restrictor
        'Maximum Bending Restrictor Bending Moment (kN.m)': input_sht_v(
            f'{line_type}_BR_AllowBM'
        ),
        'Maximum Bending Restrictor Bending Moment Percentage (%)': 0.8,
        'Maximum Bending Restrictor Shear Force (kN)': input_sht_v(
            f'{line_type}_BR_AllowSF'
        ),
        **_get_br_bm_at_locking_bending_radius(
            sht=cvd2_loads_sheet, line_type=line_type
        ),
        # Buoys
        'Minimum Distance Between Buoy Grabs (m)': 3,
        'Maximum Number of Buoys Per Grab': 2,
        'Maximum Buoys Submerged Mass Per Grab (Te)': 2.0,
        'Minimum Distance Between Buoys and VCM Flange (m)': 3,
        'Minimum Distance Between Buoys and BR End (m)': 0.1,
        # Deadweights
        'Maximum Deadweight Mass Per Grab (Te)': 0.30,
        'Minimum Distance Between Deadweights Grabs (m)': 1,
        'Minimum Distance Between Deadweights and VCM Flange (m)': 3,
        'Minimum Distance Between Deadweights and BR End (m)': 0.1,
        # Humpback
        'Expected Distance Between Humpback Slings (m)': 3,
        'Minimum Distance Between Humpback and BR End (m)': 0.1,
    }


BRBMAtLockingBendingRadius = TypedDict(
    'BRBMAtLockingBendingRadius',
    {
        'Bending Restrictor Dry Annulus Bending Moment at Locking Bending Radius (kN.m)': float,
        'Bending Restrictor Flooded Annulus Bending Moment at Locking Bending Radius (kN.m)': float,
    },
)


def _get_br_bm_at_locking_bending_radius(
    sht: xw.Sheet, line_type: LineType
) -> BRBMAtLockingBendingRadius:
    sht_v = _create_less_verbose_get_value(sht)

    if line_type == 'PO':
        column = 'S'
    elif line_type == 'UEH':
        column = 'T'
    elif line_type == 'AN':
        column = 'U'

    else:
        raise ValueError(
            'This seems an error. Make sure to specify a line type on the Excel file.'
        )

    DRY_ANNULUS_ROW = 6
    FLOODED_ANNULUS_ROW = 7

    return {
        'Bending Restrictor Dry Annulus Bending Moment at Locking Bending Radius (kN.m)': sht_v(
            f'{column}{DRY_ANNULUS_ROW}'
        ),
        'Bending Restrictor Flooded Annulus Bending Moment at Locking Bending Radius (kN.m)': sht_v(
            f'{column}{FLOODED_ANNULUS_ROW}'
        ),
    }


def _get_excel_line_type_name(sht: xw.Sheet) -> LineType:
    sht_v = _create_less_verbose_get_value(sht)

    if sht_v('PO_LineVector') == 'Yes':
        return 'PO'

    elif sht_v('AN_LineVector') == 'Yes':
        return 'AN'

    elif sht_v('UEH_LineVector') == 'Yes':
        return 'UEH'

    else:
        raise ValueError(
            'This seems an error. Make sure to specify a line type on the Excel file.'
        )


def _get_analysis_workbook(workbook_path: str) -> xw.Book:
    # HEADS UP: unfourtunately, raising ValueError freezes Orcaflex
    # TODO: somehow raise an error that doesn't freeze Orcaflex
    try:
        try:
            # If there's already an Excel instance open, use it
            return xw.Book(fullname=workbook_path)
        except Exception as e:
            print(e)
            # Else, try to open a new instance
            with xw.App() as app:
                return app.books[workbook_path]  # type: ignore

    except Exception as e:
        print(e)
        raise ValueError(
            f""""{workbook_path}" was not recognized as a valid Excel file path. 
Make sure to run this script from an environment where sys.argv[1] is the path to a valid Excel file.
Error: {e}"""
        )


def _create_less_verbose_get_value(sht: xw.Sheet):
    def _get_value(address: str):
        return cast(
            Any,
            sht.range(address).value,  # type: ignore
        )

    return _get_value
