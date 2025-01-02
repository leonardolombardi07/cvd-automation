# External imports
import OrcFxAPI  # type: ignore
from dash import dcc  # type: ignore
from plotly.graph_objects import Figure  # type: ignore
from typing import List, Dict, Union, Any, cast, Tuple
import math

# Internal imports
from DVCModel import (
    DVCModel,
    ConfigurationBuoy,
    ConfigurationDeadweight,
    get_vcm,
    get_end_fitting_data,
    get_bending_restrictor_data,
    get_adapter_data,
)


def config_graph(
    dvc_model: DVCModel,
) -> dcc.Graph:
    config_figure = get_config_figure(dvc_model)
    graph = dcc.Graph(
        figure=config_figure,
    )
    return graph


def get_config_figure(
    dvc_model: DVCModel,
) -> Figure:
    inputs = dvc_model.GetInputs()
    if inputs['analysis']['analysis_type'] == 'CVD2a':
        raise NotImplementedError(
            'CVD2a is not supported yet'
        )

    model = dvc_model.GetModel()
    config = dvc_model.GetConfiguration()

    # LLO: We are using the 'static' results from
    # the dynamic heave up simulation here
    # In terms of the charts, this is fine, but
    # it's important to recognize that this is different
    # from the static simulation results
    # (in the dynamic heave up static results, VCM is fixed)

    results = dvc_model.GetResults()
    orcaflex_results = results['orcaflex']

    line_x_rg = orcaflex_results['line_x_rg']
    line_z_rg = orcaflex_results['line_z_rg']
    line_vsc_rg = orcaflex_results['line_vertical_seabed_clearance_rg']

    line_arc_length = line_x_rg['arc_length']
    line_x = line_x_rg['y_static']
    line_z = line_z_rg['y_static']

    # Converted with
    # VCM flange (line end) as x=0
    # Seabed as y=0
    water_depth = cast(
        float,
        model.environment.WaterDepth
    )

    vcm = get_vcm(
        model=dvc_model.GetModel(),
    )
    model_vcm_flange_x = line_x[-1]

    line_x = [
        abs(x - model_vcm_flange_x)
        for x in line_x
    ]
    line_y = [
        water_depth - abs(z)
        for z in line_z
    ]

    # TODO: This is for CVD1a. Adapt to CVD2a
    vcm_flange_x = 0
    vcm_flange_y = line_y[-1]

    ef = get_end_fitting_data(
        model=model,
    )
    end_fitting_x = [
        line_x[i]
        for i, arc_length in enumerate(line_arc_length)
        if ef['start_arc_length'] <= arc_length <= ef['end_arc_length']
    ]

    end_fitting_y = [
        line_y[i]
        for i, arc_length in enumerate(line_arc_length)
        if ef['start_arc_length'] <= arc_length <= ef['end_arc_length']
    ]
    adapter = get_adapter_data(
        model=model,
    )
    adapter_x = [] if adapter is None else [
        line_x[i]
        for i, arc_length in enumerate(line_arc_length)
        if adapter['start_arc_length'] <= arc_length <= adapter['end_arc_length']
    ]

    adapter_y = [] if adapter is None else [
        line_y[i]
        for i, arc_length in enumerate(line_arc_length)
        if adapter['start_arc_length'] <= arc_length <= adapter['end_arc_length']
    ]

    br = get_bending_restrictor_data(
        model=model,
    )

    bending_restrictor_x = [] if br is None else [
        line_x[i]
        for i, arc_length in enumerate(line_arc_length)
        if br['start_arc_length'] <= arc_length <= br['end_arc_length']
    ]

    bending_restrictor_y = [] if br is None else [
        line_y[i]
        for i, arc_length in enumerate(line_arc_length)
        if br['start_arc_length'] <= arc_length <= br['end_arc_length']
    ]

    last_vertice_x = vcm.VertexX[-1]
    vcm_lift_point_x = -1*(vcm.VertexX[-2] - last_vertice_x)

    last_vertice_z = vcm.VertexZ[-1]
    vcm_lift_point_y = (vcm.VertexZ[-2] - last_vertice_z) + vcm_flange_y

    vcm_data = _get_vcm_data(
        x0=vcm_flange_x,
        y0=vcm_flange_y,
        vcm=vcm,
    )
    min_vcm_x = min([
        min(data['x'])
        for data in vcm_data
    ])

    max_vcm_y = max([
        max(data['y'])
        for data in vcm_data
    ])

    y_axis_max = 3*max_vcm_y

    x_axis_min = -1*math.ceil(abs(min_vcm_x)) - 1

    line_vsc = line_vsc_rg['y_static']
    seabed_x = [
        *line_x,
        float(x_axis_min),  # keep types consistent
    ]
    seabed_y = [
        # line_vsc is the true distance between the line
        # and the seabed, considering the seabed profile

        # (water_depth + line_z) is the distance
        # between the line and the seabed, if the seabed
        # was flat

        # vsc (double '|' below)
        # \/
        #      ______*______   (line, '*' being a node)
        # |    ____    ___ | (water_depth + z)
        # |        \___/     | vsc - (water_depth + z) = seabed_y

        # So, the difference between the two is the
        # seabed y

        -1 * (line_vsc[i] - (water_depth + line_z[i]))
        for i in range(len(line_vsc))
    ]
    seabed_y.append(seabed_y[-1])

    y_axis_min = math.ceil(
        min(seabed_y) - 2
    )
    x_axis_max = math.ceil(
        (32/20)*(y_axis_max - y_axis_min) + x_axis_min
    )

    figure = Figure(
        layout={
            'plot_bgcolor': 'white',

            'xaxis': {
                'title': 'X [m]',
                'autorange': 'reversed',  # Reverse x axis

                # Make sure there's a border around the figure x axis
                'mirror': True,
                'showline': True,
                'linecolor': 'grey',

                # Give some space between the chart and ticks
                'ticks': 'outside',
                'tickcolor': 'white',
                'ticklen': 20,

                # Spacing between ticks
                'dtick': 1,
                'tickmode': 'linear',
                'range': [
                    x_axis_min,
                    x_axis_max
                ],
                'gridcolor': 'rgb(200, 200, 200)',
            },
            'yaxis': {
                'title': 'Z [m]',
                'side': 'right',

                # Spacing between ticks
                'dtick': 1,
                'tickmode': 'linear',
                'range': [
                    y_axis_min,
                    y_axis_max
                ],

                # Make sure there's a border around the figure x axis
                'mirror': True,
                'showline': True,
                'linecolor': 'grey',

                # Give some space between the chart and ticks
                'ticks': 'outside',
                'tickcolor': 'white',
                'ticklen': 20,

                'gridcolor': 'rgb(200, 200, 200)',
            },

            'showlegend': False,
            'legend': {
                # This has no effect if showlegend is False
                'x': 0,
                'y': 0.5,
                'traceorder': 'normal',
            },
        },
        data=[
            _get_line_data(
                x=line_x,
                y=line_y,
            ),
            _get_end_fitting_data(
                x=end_fitting_x,
                y=end_fitting_y,
            ),
            _get_adapter_data(
                x=adapter_x,
                y=adapter_y,
            ),
            _get_bending_restrictor_data(
                x=bending_restrictor_x,
                y=bending_restrictor_y,
            ),
            _get_vcm_winch_data(
                x=[vcm_lift_point_x, vcm_lift_point_x],
                y=[vcm_lift_point_y, max(line_y)],
            ),
            _get_seabed_data(
                x=seabed_x,
                y=seabed_y,
            ),
            *_get_vcm_data(
                x0=vcm_flange_x,
                y0=vcm_flange_y,
                vcm=vcm,
            ),
            *_get_buoys_data(
                buoys=config['buoys'],
                line_arc_length=line_arc_length,
                line_x=line_x,
                line_y=line_y,
            ),
            *_get_deadweights_data(
                deadweights=config['deadweights'],
                line_arc_length=line_arc_length,
                line_x=line_x,
                line_y=line_y,
            ),
        ],
    )

    # Add border to figure
    figure.add_shape(  # type: ignore
        type='rect',
        xref='paper',
        yref='paper',
        x0=-0.05,
        x1=1.14,
        y0=-0.19,
        y1=1.08,
        line=dict(
            color='grey',
            width=1,
        ),
    )

    return figure


Number = Union[int, float]


FigureDataItem = Dict[
    str,
    Any,
]


def _get_line_data(
    x: List[Number],
    y: List[Number],
) -> FigureDataItem:
    return {
        'name': 'Linha',
        'mode': 'lines',
        'line_color': 'blue',
        'x': x,
        'y': y,
    }


def _get_end_fitting_data(
    x: List[Number],
    y: List[Number],
) -> FigureDataItem:
    return {
        'name': 'Conector',
        'mode': 'lines',
        'line_color': 'grey',
        'line_width': 8,
        'x': x,
        'y': y,
    }


def _get_adapter_data(
    x: List[Number],
    y: List[Number],
) -> FigureDataItem:
    return {
        'name': 'Adaptador',
        'mode': 'lines',
        'line_color': 'green',
        'line_width': 8,
        'x': x,
        'y': y,
    }


def _get_bending_restrictor_data(
    x: List[Number],
    y: List[Number],
) -> FigureDataItem:
    return {
        'name': 'Vértebra',
        'mode': 'lines+markers',
        'line_color': 'gold',
        'line_width': 8,
        'marker_size': 12,
        'marker_color': 'gold',
        'marker_symbol': 'circle',
        'x': x,
        'y': y,
    }


def _get_seabed_data(
    x: List[Number],
    y: List[Number],
) -> FigureDataItem:
    return {
        'name': 'Lamina d\'água',
        'mode': 'lines',
        'line_color': 'red',
        'x': x,
        'y': y,
    }


def _get_vcm_winch_data(
    x: List[Number],
    y: List[Number],
) -> FigureDataItem:
    return {
        'name': 'Guincho MCV',
        'mode': 'lines',
        'line_color': 'green',
        'x': x,
        'y': y,
    }


def _get_buoys_data(
    buoys: List[ConfigurationBuoy],
    line_arc_length: List[float],
    line_x: List[float],
    line_y: List[float],
) -> List[FigureDataItem]:
    buoy_height = 4
    figure_data: List[FigureDataItem] = []

    def _find_xy_in_line(position: float) -> Tuple[Number, Number]:
        index = min(
            range(len(line_x)),
            key=lambda i: abs(line_x[i] - position)
        )

        x = line_x[index]
        y = line_y[index]

        return (x, y)

    for buoy in buoys:
        position = buoy[0]
        submerged_mass = buoy[1]
        buoy_name = f'Bóia - {submerged_mass}kgf'

        if isinstance(position, int):
            # Single grab
            position_as_int = position  # not sure why this is necessary to avoid type errors
            closest_arc_length_index = min(
                range(len(line_arc_length)),
                key=lambda i: abs(line_arc_length[i] - position_as_int)
            )

            figure_data.append({
                'name': buoy_name,
                'mode': 'lines',
                'line_color': 'lightgreen',
                'x': [
                    line_x[closest_arc_length_index],
                    line_x[closest_arc_length_index]
                ],
                'y': [
                    line_y[closest_arc_length_index],
                    line_y[closest_arc_length_index] + buoy_height
                ],
            })

        else:
            # Double grab

            first_position = position[0]
            second_position = position[1]
            half_position = (first_position + second_position) / 2

            half_line_x, half_line_y = _find_xy_in_line(half_position)

            # LLO: Buoy links won't have exactly buoy height, but this is
            # simple enough for now
            buoy_top_y = half_line_y + buoy_height

            # First buoy
            first_line_x, first_line_y = _find_xy_in_line(first_position)

            figure_data.append({
                'name': buoy_name,
                'mode': 'lines',
                'line_color': 'lightgreen',
                'x': [
                    first_line_x,
                    half_line_x
                ],
                'y': [
                    first_line_y,
                    buoy_top_y
                ],
            })

            # Second buoy
            second_line_x, second_line_y = _find_xy_in_line(second_position)

            figure_data.append({
                'name': buoy_name,
                'mode': 'lines',
                'line_color': 'lightgreen',
                'x': [
                    second_line_x,
                    half_line_x
                ],
                'y': [
                    second_line_y,
                    buoy_top_y
                ],
            })

    return figure_data


def _get_deadweights_data(
    deadweights: List[ConfigurationDeadweight],
    line_arc_length: List[float],
    line_x: List[float],
    line_y: List[float],
) -> List[FigureDataItem]:
    figure_data: List[FigureDataItem] = []

    for deadweight in deadweights:
        position = deadweight[0]
        mass = deadweight[1]

        closest_arc_length_index = min(
            range(len(line_arc_length)),
            key=lambda i: abs(line_arc_length[i] - position)
        )

        x = line_x[closest_arc_length_index]
        y = line_y[closest_arc_length_index]

        figure_data.append({
            'name': f'Peso Morto - {mass}kg',
            'mode': 'markers',
            'marker_size': 20,
            'marker_color': 'pink',
            'x': [x],
            'y': [y],
        })

    return figure_data


def _get_vcm_data(
    x0: Number,
    y0: Number,
    vcm: OrcFxAPI.OrcaFlexObject,
) -> List[FigureDataItem]:
    x: List[float] = vcm.VertexX
    z: List[float] = vcm.VertexZ

    last_vertice_x = vcm.VertexX[-1]
    last_vertice_z = vcm.VertexZ[-1]

    vertices: List[
        Tuple[Number, Number]
    ] = [
        (-1*(x_i - last_vertice_x), (z_i - last_vertice_z) + y0)
        for x_i, z_i in zip(x, z)
    ]

    edge_from: List[int] = vcm.EdgeFrom
    edge_to: List[int] = vcm.EdgeTo

    edges: List[
        Tuple[int, int]
    ] = [
        # Subtract 1 to convert from 1-based to 0-based indexing
        (edge_from[i] - 1, edge_to[i] - 1)
        for i in range(len(edge_from))
    ]

    figure_data: List[FigureDataItem] = []

    for i, (v1_idx, v2_idx) in enumerate(edges):
        v1 = vertices[v1_idx]
        v2 = vertices[v2_idx]

        figure_data.append({
            'name': f'MCV',
            'mode': 'lines',
            'line_color': 'red',
            'x': [v1[0], v2[0]],
            'y': [v1[1], v2[1]],
            'showlegend': i == 0,
        })

    return figure_data
