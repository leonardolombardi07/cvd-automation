# External imports
from dash import html  # type: ignore

# Internal imports
from DVCModel import DVCModel
from .config_graph import (
    config_graph,
    get_config_figure as get_config_figure,
)
from .validations_table import validations_table
from .config_table import config_table


def layout(dvc_model: DVCModel):
    config = dvc_model.GetConfiguration()

    return html.Div(
        [
            html.H1('Solução 1'),
            html.Div(
                [
                    config_graph(
                        dvc_model=dvc_model,
                    ),
                    config_table(config=config),
                ],
                style={
                    'display': 'flex',
                    'min-height': '600px',
                    'margin': '20px 0',
                },
            ),
            validations_table(
                dvc_model=dvc_model,
            ),
        ],
        style={
            'padding': '0 20px 30px',
        },
    )
