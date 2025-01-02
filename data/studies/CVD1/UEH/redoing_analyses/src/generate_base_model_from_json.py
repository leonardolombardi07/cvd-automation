from main import get_json_data, create_base_model  # type: ignore
import os

WORKBOOK_PATH = r"C:\software\cvd_automation\assets\sample\CVD1\UEH\0770\CA-ANA-CVD1-550T-0770.xlsm"
'''Must contain the .json files'''


def _generate_base_model_from_json():
    data, bs_data = get_json_data(
        working_folder=os.path.dirname(WORKBOOK_PATH),
    )
    model = create_base_model(
        data=data,
        bs_data=bs_data,
        workbook_path=WORKBOOK_PATH
    )
    model.SaveData(  # type: ignore
        os.path.join(os.path.dirname(WORKBOOK_PATH), "base_model.dat")
    )


if __name__ == '__main__':
    _generate_base_model_from_json()
