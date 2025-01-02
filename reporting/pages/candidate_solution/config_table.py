# External imports
from dash import html, dash_table  # type: ignore
from typing import List, TypedDict
import pandas as pd

# Internal imports
from DVCModel import Configuration, ConfigurationBuoy, ConfigurationDeadweight


class BuoyRow(TypedDict):
    number: str
    position: str
    type: str


def config_table(
    config: Configuration,
) -> html.Div:
    buoys = config['buoys']
    deadweights = config['deadweights']

    return html.Div([
        _buoys_table(buoys=buoys),
        _deadweights_table(deadweights=deadweights)
    ])


class DeadweightRow(TypedDict):
    number: str
    position: str
    mass: str


def _buoys_table(
    buoys: List[ConfigurationBuoy],
) -> dash_table.DataTable:
    data: List[BuoyRow] = [
        {
            'number': str(i + 1),
            'position': str(buoy['position']),
            'type': f'{buoy["submerged_mass"]}kgf'
        }
        for i, buoy in enumerate(buoys)
    ]

    df = pd.DataFrame(data)

    table = dash_table.DataTable(
        id='config-table',
        data=df.to_dict('records'),  # type: ignore

        # Define two header rows - one for title, one for column names
        columns=[
            {'name': ['Flutuadores', 'Número'], 'id': 'number'},
            {'name': ['Flutuadores', 'Posição [m]'], 'id': 'position'},
            {'name': ['Flutuadores', 'Tipo'], 'id': 'type'}
        ],

        merge_duplicate_headers=True,  # This merges the "Flutuadores" cells

        style_data={
            'textAlign': 'center'
        },
        style_header={
            'backgroundColor': 'lightgrey',
            'fontWeight': 'bold',
            'textAlign': 'center'
        },
        style_cell={'padding': '10px'},
        style_as_list_view=True,
    )

    return table


def _deadweights_table(
    deadweights: List[ConfigurationDeadweight],
) -> dash_table.DataTable:
    data: List[DeadweightRow] = [
        {
            'number': str(i + 1),
            'position': str(deadweight['position']),
            'mass': str(deadweight['mass'])
        }
        for i, deadweight in enumerate(deadweights)
    ]

    df = pd.DataFrame(data)

    table = dash_table.DataTable(
        id='config-table',
        data=df.to_dict('records'),  # type: ignore

        # Define two header rows - one for title, one for column names
        columns=[
            {'name': ['Pesos Mortos', 'Número'], 'id': 'number'},
            {'name': ['Pesos Mortos', 'Posição [m]'], 'id': 'position'},
            {'name': ['Pesos Mortos', 'Peso [kg]'], 'id': 'mass'}
        ],

        merge_duplicate_headers=True,  # This merges the "Pesos Mortos" cells

        style_data={
            'textAlign': 'center'
        },
        style_header={
            'backgroundColor': 'lightgrey',
            'fontWeight': 'bold',
            'textAlign': 'center'
        },
        style_cell={'padding': '10px'},
        style_as_list_view=True,
    )

    return table
