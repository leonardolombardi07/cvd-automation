import concurrent.futures as cf
import OrcFxAPI
from typing import List, TypedDict
import time
import json


class Statistics(TypedDict):
    min_time: float
    max_time: float
    avg_time: float


TimeToSaveModel = float
TimeToLoadModel = float


class MethodResult(TypedDict):
    times_to_save_model: List[TimeToLoadModel]
    save_statistics: Statistics
    times_to_load_model: List[TimeToLoadModel]
    load_statistics: Statistics


class StudyResult(TypedDict):
    num_of_files_to_load: int
    loading_from_saved_files: MethodResult
    loading_from_buffer: MethodResult


NUM_OF_FILES_TO_LOAD = 20


def _main():
    study_result: StudyResult = {
        'num_of_files_to_load': NUM_OF_FILES_TO_LOAD,
        'loading_from_saved_files': _loading_from_saved_files(),
        'loading_from_buffer': _loading_from_buffer(),
    }

    with open('loading_and_saving_models_study_results.json', 'w') as f:
        json.dump(study_result, f, indent=4)


def _loading_from_saved_files() -> MethodResult:
    model = _create_model()

    saved_model_paths: List[str] = []
    times_to_save_model: List[TimeToSaveModel] = []

    for _i in range(NUM_OF_FILES_TO_LOAD):
        _change_something_in_model(model)

        model_path = f'path_{_i}.yml'

        start = time.time()
        model.SaveData(  # type: ignore
            filename=model_path,
        )
        times_to_save_model.append(time.time() - start)

        saved_model_paths.append(model_path)

    with cf.ProcessPoolExecutor() as executor:
        futures = [
            executor.submit(
                _load_model_from_file,
                model_path=model_path,
            )
            for model_path in saved_model_paths
        ]

        done, not_done = cf.wait(
            fs=futures,
            return_when=cf.ALL_COMPLETED,
        )

        if len(not_done) > 0:
            raise Exception('Some futures did not complete')

        times_to_load_model = [future.result() for future in done]

        return {
            'save_statistics': _get_statistics(times_to_save_model),
            'load_statistics': _get_statistics(times_to_load_model),
            'times_to_save_model': times_to_save_model,
            'times_to_load_model': times_to_load_model,
        }


def _loading_from_buffer() -> MethodResult:
    model = _create_model()

    model_buffers: List[bytes] = []
    times_to_save_model: List[TimeToSaveModel] = []
    for _i in range(NUM_OF_FILES_TO_LOAD):
        _change_something_in_model(model)

        start = time.time()
        buffer = model.SaveDataMem(dataFileType=OrcFxAPI.DataFileType.Text)
        times_to_save_model.append(time.time() - start)

        model_buffers.append(buffer)

    with cf.ProcessPoolExecutor() as executor:
        futures = [
            executor.submit(
                _load_model_from_buffer,
                buffer=buffer,
            )
            for buffer in model_buffers
        ]

        done, not_done = cf.wait(
            fs=futures,
            return_when=cf.ALL_COMPLETED,
        )

        if len(not_done) > 0:
            raise Exception('Some futures did not complete')

        times_to_load_model = [future.result() for future in done]

        return {
            'save_statistics': _get_statistics(times_to_save_model),
            'load_statistics': _get_statistics(times_to_load_model),
            'times_to_save_model': times_to_save_model,
            'times_to_load_model': times_to_load_model,
        }


def _create_model():
    return OrcFxAPI.Model()


def _change_something_in_model(model: OrcFxAPI.Model):
    pass


def _load_model_from_buffer(buffer: bytes) -> TimeToLoadModel:
    start = time.time()
    model = OrcFxAPI.Model()
    model.LoadDataMem(
        buffer=buffer,
        dataFileType=OrcFxAPI.DataFileType.Text,
    )
    return time.time() - start


def _load_model_from_file(model_path: str) -> TimeToLoadModel:
    start = time.time()
    model = OrcFxAPI.Model()
    model.LoadData(  # type: ignore
        filename=model_path,
    )
    return time.time() - start


def _get_statistics(times: List[TimeToLoadModel]) -> Statistics:
    return {
        'min_time': min(times),
        'max_time': max(times),
        'avg_time': sum(times) / len(times),
    }


if __name__ == '__main__':
    _main()
