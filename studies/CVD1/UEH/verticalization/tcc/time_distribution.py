# External imports
import json
from typing import TypedDict, Dict, List, Any, Set, cast
import os
import plotly.graph_objects as go  # type: ignore
import statistics

# Internal imports
# from DVCModel import (
#     VerticalizationResult,
#     Configuration,
# )
# from data.inputs import (
#     AnalysisId,
# )

AnalysisId = str
Configuration = Any
VerticalizationResult = Any


class BenchmarkInputs(TypedDict):
    analysis_ids: List[AnalysisId]
    configurations: List[Configuration]


class ResultForConfiguration(TypedDict):
    configuration: Configuration
    verticalization_result: VerticalizationResult


ResultForAnalysis = List[ResultForConfiguration]


BenchmarkOutputPerAnalysis = Dict[
    str,  # analysis_id
    ResultForAnalysis,
]


DIRECTORY_OF_THIS_FILE = os.path.dirname(os.path.abspath(__file__))

BENCHMARK_RESULTS_PATH = r'C:\software\cvd_automation\studies\CVD1\UEH\verticalization\2025-01-14_19-49-43\benchmark_2025-01-14_19-49-38.json'


def get_data() -> BenchmarkOutputPerAnalysis:
    with open(BENCHMARK_RESULTS_PATH, 'r') as f:
        return cast(
            BenchmarkOutputPerAnalysis,
            json.load(f)['outputs'],
        )


DATA = get_data()


def generate_plots():
    seconds_to_run: List[float] = []
    for _analysis_id, results in DATA.items():
        for result in results:
            config = result['configuration']
            if len(config['buoys']) > 0 or len(config['deadweights']) > 0:
                continue

            vert_result_iterations = result['verticalization_result'][
                'iterations'
            ]

            for it in vert_result_iterations:
                seconds_to_run.append(it['seconds_to_run'])

    # Plotar histograma com os tempos de execução (considerando só a primeira verticalização)
    time_hist_fig = go.Figure()
    time_hist_fig.add_trace(  # type: ignore
        go.Histogram(
            x=seconds_to_run,
            nbinsx=40,
        )
    )

    average_seconds_to_run = statistics.mean(seconds_to_run)
    time_hist_fig.add_vline(  # type: ignore
        x=average_seconds_to_run,
        line_dash='dash',
        line_color='red',
        annotation_text=f'Média: {round(average_seconds_to_run, 2)}s',
        annotation_position='top',
    )

    time_hist_fig.update_layout(  # type: ignore
        # title='Distribuição do Tempo para Convergir (Configuração Base)',
        xaxis_title='Tempo de Execução [s]',
        yaxis_title='Contagem',
    )

    # Plotar histograma com tempos para verticalização de modelo base
    seconds_to_verticalize: List[float] = []

    for _analysis_id, results in DATA.items():
        for result in results:
            config = result['configuration']
            if len(config['buoys']) > 0 or len(config['deadweights']) > 0:
                continue

            vert_result = result['verticalization_result']
            seconds_to_verticalize.append(vert_result['seconds_to_run'])

    vert_time_hist_fig = go.Figure()
    vert_time_hist_fig.add_trace(  # type: ignore
        go.Histogram(
            x=seconds_to_verticalize,
            nbinsx=40,
        )
    )
    avg_seconds_to_verticalize = statistics.mean(seconds_to_verticalize)
    vert_time_hist_fig.add_vline(  # type: ignore
        x=avg_seconds_to_verticalize,
        line_dash='dash',
        line_color='red',
        annotation_text=f'Média: {round(avg_seconds_to_verticalize, 2)}s',
        annotation_position='top',
    )
    vert_time_hist_fig.update_layout(  # type: ignore
        # title='Distribuição do Tempo para Verticalizar (Configuração Base)',
        xaxis_title='Tempo para Verticalizar [s]',
        yaxis_title='Contagem',
    )

    # Plotar histograma com tempos para verticalização de modelos que NÃO SÃO base
    seconds_to_verticalize_not_base: List[float] = []

    for _analysis_id, results in DATA.items():
        for result in results:
            config = result['configuration']
            if len(config['buoys']) == 0 and len(config['deadweights']) == 0:
                continue

            vert_result = result['verticalization_result']
            seconds_to_verticalize_not_base.append(
                vert_result['seconds_to_run']
            )

    vert_time_hist_not_base_fig = go.Figure()
    vert_time_hist_not_base_fig.add_trace(  # type: ignore
        go.Histogram(
            x=seconds_to_verticalize_not_base,
            nbinsx=40,
        )
    )
    avg_seconds_to_verticalize = statistics.mean(
        seconds_to_verticalize_not_base
    )
    vert_time_hist_not_base_fig.add_vline(  # type: ignore
        x=avg_seconds_to_verticalize,
        line_dash='dash',
        line_color='red',
        annotation_text=f'Média: {round(avg_seconds_to_verticalize, 2)}s',
        annotation_position='top',
    )

    vert_time_hist_not_base_fig.update_layout(  # type: ignore
        # title='Distribuição do Tempo para Verticalizar (Configurações Não Base)',
        xaxis_title='Tempo para Verticalizar [s]',
        yaxis_title='Contagem',
    )

    return time_hist_fig, vert_time_hist_fig, vert_time_hist_not_base_fig


def print_configurations():
    configs: List[Configuration] = []
    for _analysis_id, results in DATA.items():
        for result in results:
            configs.append(result['configuration'])

    # Set of configurations
    configs_set: Set[Configuration] = set()
    for config in configs:
        configs_set.add(json.dumps(config, sort_keys=True))

    print(f'Número de configurações: {len(configs_set)}')
    print('Configurações:')
    for config in configs_set:
        print(config)


if __name__ == '__main__':
    print_configurations()
    time_hist_fig, vert_time_hist_fig, vert_time_hist_not_base_fig = (
        generate_plots()
    )

    # Download all as png
    time_hist_fig.write_image(  # type: ignore
        os.path.join(
            DIRECTORY_OF_THIS_FILE,
            'distribuicao_tempo_para_calculo_estatico.png',
        )
    )
    vert_time_hist_fig.write_image(  # type: ignore
        os.path.join(
            DIRECTORY_OF_THIS_FILE,
            'distribuicao_tempo_verticalizacao_modelo_base.png',
        )
    )
    vert_time_hist_not_base_fig.write_image(  # type: ignore
        os.path.join(
            DIRECTORY_OF_THIS_FILE,
            'distribuicao_tempo_verticalizacao_configuracoes.png',
        )
    )
