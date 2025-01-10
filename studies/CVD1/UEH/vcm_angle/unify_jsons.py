import os
import shutil


def _get_results_path(analysis_id: str) -> str:
    return f'C:\\software\\cvd_automation\\studies\\CVD1\\UEH\\vcm_angle\\{analysis_id}\\results.json'


json_paths = [
    _get_results_path('0361'),
    _get_results_path('0432'),
    _get_results_path('0512'),
    _get_results_path('0523'),
    _get_results_path('0529'),
    _get_results_path('0553'),
    _get_results_path('0563'),
    _get_results_path('0614'),
    _get_results_path('0662'),
    _get_results_path('0679'),
    _get_results_path('0692'),
    _get_results_path('0752'),
]


def main():
    # Copy all jsons to a folder "jsons"

    os.makedirs(name='jsons', exist_ok=True)

    for json_path in json_paths:
        json_dirname = os.path.basename(os.path.dirname(json_path))
        shutil.copyfile(
            src=json_path,
            dst=f'jsons/{json_dirname}.json',
        )


if __name__ == '__main__':
    main()
