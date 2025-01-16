# External imports
import dash  # type: ignore
from dash import html, dcc, Input, Output, State  # type: ignore
from dash.exceptions import PreventUpdate  # type: ignore
import plotly.graph_objects as go  # type: ignore
import json
import base64
import statistics
from collections import Counter
from dataclasses import dataclass
from typing import (
    Dict,
    List,
    Optional,
    TypedDict,
    Tuple,
    Union,
    cast,
)

# Internal imports
from DVCModel import (
    VerticalizationResultStatus,
    ConvergedVerticalizationIteration,
    VerticalizationResult,
    Configuration,
)


app = dash.Dash(__name__)


def get_verticalization_analysis_benchmark_app() -> dash.Dash:
    return app


def StatisticsLabel(
    label: str,
    id: str,
    placeholder: Union[str, int] = '-',
):
    return html.Div(
        children=[
            html.H3(
                label,
                # Give it a greyer color
                style={
                    'margin': '0',
                    'color': '#666666',
                },
            ),
            html.H2(
                placeholder,
                id=id,
                style={
                    'margin': '0',
                },
            ),
        ],
    )


class ResultForConfiguration(TypedDict):
    configuration: Configuration
    verticalization_result: VerticalizationResult


Data = Dict[
    str,  # Model ID
    List[ResultForConfiguration],
]


@dataclass
class AnalysisStats:
    base_config_time: float
    other_config_times: List[float]
    status_distribution: Dict[VerticalizationResultStatus, int]


def _calculate_overall_stats(data: Data) -> AnalysisStats:
    all_base_times: List[float] = []
    all_other_times: List[float] = []
    status_counter: Counter[VerticalizationResultStatus] = Counter()

    for model_results in data.values():
        if not model_results:
            continue

        all_base_times.append(
            model_results[0]['verticalization_result']['seconds_to_run']
        )
        all_other_times.extend(
            r['verticalization_result']['seconds_to_run']
            for r in model_results[1:]
        )

        for result in model_results:
            status_counter[result['verticalization_result']['status']] += 1

    if not all_base_times:
        raise ValueError('No data available')

    return AnalysisStats(
        base_config_time=statistics.mean(all_base_times),
        other_config_times=all_other_times,
        status_distribution=dict(status_counter),
    )


def _create_status_distribution_figure(
    status_distribution: Dict[VerticalizationResultStatus, int],
) -> go.Figure:
    fig = go.Figure(
        data=[
            go.Bar(
                x=list(status_distribution.keys()),
                y=list(status_distribution.values()),
                text=list(status_distribution.values()),
                textposition='auto',
            )
        ]
    )
    fig.update_layout(  # type: ignore
        title='Distribution of Verticalization Status',
        xaxis_title='Status',
        yaxis_title='Count',
        showlegend=False,
    )
    return fig


def _create_angle_length_figure(
    result: ResultForConfiguration,
) -> go.Figure:
    fig = go.Figure()

    # Converged iterations
    converged_iterations = [
        it
        for it in result['verticalization_result']['iterations']
        if it['converged']
    ]
    if converged_iterations:
        converged_it = cast(
            List[ConvergedVerticalizationIteration], converged_iterations
        )
        fig.add_trace(  # type: ignore
            go.Scatter(
                x=[it['length'] for it in converged_it],
                y=[it['angle'] for it in converged_it],
                mode='lines+markers',
                name='Converged',
                hovertemplate=(
                    'Length: %{x:.2f}<br>'
                    'Angle: %{y:.2f}<br>'
                    'Time to Run: %{customdata:.2f}s'
                ),
                customdata=[it['seconds_to_run'] for it in converged_it],
            )
        )

    # Not converged iterations
    not_converged_iterations = [
        it
        for it in result['verticalization_result']['iterations']
        if not it['converged']
    ]
    if not_converged_iterations:
        fig.add_trace(  # type: ignore
            go.Scatter(
                x=[it['length'] for it in not_converged_iterations],
                y=[0 for _ in not_converged_iterations],  # Plotting at y=0
                mode='markers',
                name='Not Converged',
                marker=dict(color='red'),
                hovertemplate=(
                    'Length: %{x:.2f}<br>' 'Time: %{customdata:.2f}s'
                ),
                customdata=[
                    it['seconds_to_run'] for it in not_converged_iterations
                ],
            )
        )

    fig.update_layout(  # type: ignore
        title='Angle vs Length',
        xaxis_title='Length',
        yaxis_title='Angle',
        showlegend=True,
    )
    return fig


def _create_clearance_length_figure(
    result: ResultForConfiguration,
) -> go.Figure:
    fig = go.Figure()

    # Converged iterations
    converged_iterations = [
        it
        for it in result['verticalization_result']['iterations']
        if it['converged']
    ]
    if converged_iterations:
        converged_it = cast(
            List[ConvergedVerticalizationIteration], converged_iterations
        )
        fig.add_trace(  # type: ignore
            go.Scatter(
                x=[it['length'] for it in converged_it],
                y=[it['clearance'] for it in converged_it],
                mode='lines+markers',
                name='Converged',
                hovertemplate=(
                    'Length: %{x:.2f}<br>'
                    'Clearance: %{y:.2f}<br>'
                    'Time: %{customdata:.2f}s'
                ),
                customdata=[it['seconds_to_run'] for it in converged_it],
            )
        )

    # Not converged iterations
    not_converged_iterations = [
        it
        for it in result['verticalization_result']['iterations']
        if not it['converged']
    ]
    if not_converged_iterations:
        fig.add_trace(  # type: ignore
            go.Scatter(
                x=[it['length'] for it in not_converged_iterations],
                y=[0 for _ in not_converged_iterations],  # Plotting at y=0
                mode='markers',
                name='Not Converged',
                marker=dict(color='red'),
                hovertemplate=(
                    'Length: %{x:.2f}<br>' 'Time: %{customdata:.2f}s'
                ),
                customdata=[
                    it['seconds_to_run'] for it in not_converged_iterations
                ],
            )
        )

    fig.update_layout(  # type: ignore
        title='Clearance vs Length',
        xaxis_title='Length',
        yaxis_title='Clearance',
        showlegend=True,
    )
    return fig


@app.callback(  # type: ignore
    [
        Output('upload-status', 'children'),
        Output('model-selector', 'options'),
        Output('benchmark-data', 'data'),
    ],
    Input('upload-benchmark', 'contents'),
    State('upload-benchmark', 'filename'),
)
def update_upload_status(
    contents: Optional[str],
    filename: Optional[str],
) -> Tuple[str, List[Dict[str, str]], Data]:
    if contents is None:
        raise PreventUpdate

    content_string = contents.split(',')[1]
    decoded = base64.b64decode(content_string)
    data = json.loads(decoded.decode('utf-8'))

    options = [
        {'label': model_id, 'value': model_id}
        for model_id in data['outputs'].keys()
    ]

    return f'Loaded file: {filename}', options, data['outputs']


@app.callback(  # type: ignore
    [
        Output('number-of-models', 'children'),
        Output('number-of-configurations-per-model', 'children'),
        Output('overall-base-config-time', 'children'),
        Output('overall-status-distribution', 'figure'),
        Output('overall-time-distribution', 'figure'),
    ],
    Input('benchmark-data', 'data'),
)
def update_overall_statistics(
    data: Optional[Data],
) -> Tuple[
    str,
    str,
    str,
    go.Figure,
    go.Figure,
]:
    if data is None:
        raise PreventUpdate

    stats = _calculate_overall_stats(data)

    status_fig = _create_status_distribution_figure(stats.status_distribution)

    time_fig = go.Figure(
        data=[
            go.Histogram(
                x=stats.other_config_times,
            ),
        ],
    )

    average = statistics.mean(stats.other_config_times)
    time_fig.add_vline(  # type: ignore
        x=average,
        line_dash='dash',
        line_color='red',
        annotation_text=f'Average: {round(average, 2)}s',
        annotation_position='top',
    )

    time_fig.update_layout(  # type: ignore
        title='Distribution of All Verticalization Times <br><sup>Excluding Base Configuration</sup>',
        xaxis_title='Time (seconds)',
        yaxis_title='Count',
    )

    first_model = data[list(data.keys())[0]]

    return (
        f'{len(data.keys())}',  # Number of models
        f'{len(first_model)}',  # Number of configurations per model
        f'{stats.base_config_time:.2f}s',  # Average base configuration verticalization time
        status_fig,  # Overall status distribution figure
        time_fig,  # Overall time distribution figure
    )


@app.callback(  # type: ignore
    Output('config-selector', 'options'),
    [
        Input('model-selector', 'value'),
        Input('benchmark-data', 'data'),
    ],
)
def update_config_options(
    selected_model: Optional[str],
    data: Optional[Data],
) -> List[Dict[str, Union[str, int]]]:
    if not selected_model or not data:
        raise PreventUpdate

    results = data[selected_model]
    return [
        {'label': f'Configuration {i}', 'value': i} for i in range(len(results))
    ]


@app.callback(  # type: ignore
    [
        Output('human-readable-config', 'children'),
        Output('angle-length-plot', 'figure'),
        Output('clearance-length-plot', 'figure'),
    ],
    [
        Input('model-selector', 'value'),
        Input('config-selector', 'value'),
        Input('benchmark-data', 'data'),
    ],
)
def update_model_specific_sections(
    selected_model: Optional[str],
    selected_config: Optional[int],
    data: Optional[Data],
) -> Tuple[str, go.Figure, go.Figure]:
    if selected_config is None:
        raise PreventUpdate

    if selected_model is None:
        raise PreventUpdate

    if data is None:
        raise PreventUpdate

    results = data[selected_model]
    result = results[selected_config]

    return (
        _human_readable_config(result['configuration']),
        _create_angle_length_figure(result),
        _create_clearance_length_figure(result),
    )


def _human_readable_config(config: Configuration) -> str:
    return f'Buoys: {config["buoys"]}\n' f'Deadweights: {config["deadweights"]}'


app.layout = html.Div(
    style={
        'padding': '10px 20px',
    },
    children=[
        html.H1('Verticalization Benchmark Analysis'),
        # File upload section
        html.Div(
            [
                html.Label('Select Benchmark File:'),
                dcc.Upload(
                    id='upload-benchmark',
                    children=html.Div(
                        ['Drag and Drop or ', html.A('Select a File')]
                    ),
                    style={
                        'width': '100%',
                        'height': '60px',
                        'lineHeight': '60px',
                        'borderWidth': '1px',
                        'borderStyle': 'dashed',
                        'borderRadius': '5px',
                        'textAlign': 'center',
                        'margin': '10px',
                        'margin-bottom': '20px',
                    },
                ),
                html.Div(id='upload-status'),
            ]
        ),
        # Overall statistics section
        html.Div(
            [
                html.H2('Overall Statistics'),
                html.Div(
                    style={
                        'display': 'flex',
                        'flex-direction': 'row',
                        'gap': '20px',
                    },
                    children=[
                        StatisticsLabel(
                            label='Number of Models',
                            id='number-of-models',
                        ),
                        StatisticsLabel(
                            label='Tried Configurations per Model',
                            id='number-of-configurations-per-model',
                        ),
                        StatisticsLabel(
                            label='Average Base Configuration Verticalization Time',
                            id='overall-base-config-time',
                        ),
                    ],
                ),
                dcc.Graph(id='overall-time-distribution'),
                dcc.Graph(id='overall-status-distribution'),
            ]
        ),
        # Model-specific section
        html.Div(
            [
                html.H2('Model-Specific Analysis'),
                html.Label('Select Model:'),
                dcc.Dropdown(
                    id='model-selector',
                    style={
                        'margin-bottom': '10px',
                    },
                ),
                html.Label('Select Configuration:'),
                dcc.Dropdown(
                    id='config-selector',
                ),
                html.Div(
                    [html.P(children='-', id='human-readable-config')],
                    style={
                        'display': 'flex',
                        'flex-direction': 'row',
                        'gap': '20px',
                    },
                ),
                dcc.Graph(id='angle-length-plot'),
                dcc.Graph(id='clearance-length-plot'),
            ]
        ),
        # Store for the loaded data
        dcc.Store(id='benchmark-data'),
    ],
)
