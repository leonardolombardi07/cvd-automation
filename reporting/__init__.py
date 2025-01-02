# External imports
import os
from dash import Dash  # type: ignore

# Internal imports
from .pages.candidate_solution import (
    layout as candidate_solution_page,
    get_config_figure,  # type: ignore
)
from DVCModel import DVCModel


def download_configure_figure_as_html(
    dvc_model: DVCModel,
    path: str,
) -> None:
    config_figure = get_config_figure(
        dvc_model=dvc_model,
    )

    config_figure.write_html(  # type: ignore
        file=path,
        include_plotlyjs='cdn',
    )


def app(dvc_model: DVCModel) -> Dash:
    app = Dash()

    app.layout = candidate_solution_page(
        dvc_model=dvc_model,
    )

    return app
