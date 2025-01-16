from natsort import natsorted
import json
import plotly.graph_objects as go
import os
from natsort import natsorted
import plotly.express as px
import math
import numpy as np

json_files = [
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0361\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0393\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0432\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0512\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0523\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0529\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0553\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0563\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0614\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0662\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0679\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0692\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0752\results.json',
    r'C:\software\cvd_automation\studies\CVD1\UEH\vcm_angle\0752\results.json'
]

output_dir = (
    r'C:\software\cvd_automation\studies\CVD1\UEH\vcm_angle\plots_clearance'
)
os.makedirs(output_dir, exist_ok=True)


def get_color_scale_value(num_buoys, num_weights, max_items):
    if num_buoys == 0 and num_weights == 0:
        return 0.5
    elif num_buoys > 0:
        return 0.5 + (num_buoys / (2 * max_items))
    else:
        return 0.5 - (num_weights / (2 * max_items))


def find_clearance_intersection(lengths, clearances, target_clearance=0.5):
    """Find where clearance crosses target value using interpolation"""
    if len(lengths) < 2:
        return None

    # Convert to absolute values and subtract target
    clearances_adj = np.abs(clearances) - target_clearance

    # Find where sign changes (crosses target)
    sign_changes = np.where(np.diff(np.signbit(clearances_adj)))[0]

    if len(sign_changes) == 0:
        return None

    # For each sign change, interpolate to find exact crossing
    intersections = []
    for idx in sign_changes:
        x1, x2 = lengths[idx : idx + 2]
        y1, y2 = clearances_adj[idx : idx + 2]

        if y1 == y2:  # Avoid division by zero
            x_intersect = x1
        else:
            x_intersect = x1 + (-y1 * (x2 - x1) / (y2 - y1))

        intersections.append(x_intersect)

    return intersections


for json_file in json_files:
    with open(json_file, 'r') as f:
        data = json.load(f)

    folder_name = os.path.basename(os.path.dirname(json_file))
    fig = go.Figure()
    all_traces = {}
    clearance_lines = []  # Store clearance intersection points

    # First pass: determine maximum number of items for color scaling
    max_items = 1
    for config_data in data.values():
        num_buoys = len(config_data['configuration']['buoys'])
        num_weights = len(config_data['configuration']['deadweights'])
        max_items = max(max_items, num_buoys, num_weights)

    colors = px.colors.sequential.Viridis

    count = 0
    for config_name, config_data in data.items():
        if config_name in ['config_3.yml', 'config_13.yml']:
            continue

        num_buoys = len(config_data['configuration']['buoys'])
        num_weights = len(config_data['configuration']['deadweights'])

        count += 1

        label = f'Configuração {count}'
        if num_buoys > 0:
            buoy_pos = config_data['configuration']['buoys'][0][0]
            buoy_mass = math.ceil(config_data['configuration']['buoys'][0][1])
            label += f" ({num_buoys} flutuador{'es' if num_buoys > 1 else ''} de {buoy_mass}kgf em {buoy_pos}m)"
        elif num_weights > 0:
            weight_pos = config_data['configuration']['deadweights'][0][0]
            weight_mass = int(
                config_data['configuration']['deadweights'][0][1] * 1000
            )
            label += f' ({num_weights} peso{"s" if num_weights > 1 else ""} morto{"s" if num_weights > 1 else ""} de {weight_mass}kg em {weight_pos}m)'
        else:
            label += ' (base)'

        lengths, angles, clearances = [], [], []
        for result in config_data['results']:
            if result['converged'] and result['angle'] is not None:
                lengths.append(result['length'])
                angles.append(result['angle'])
                clearances.append(result['clearance'])

        # Calculate color
        color_value = get_color_scale_value(num_buoys, num_weights, max_items)
        color_index = int(color_value * (len(colors) - 1))
        color = colors[color_index]

        if lengths and clearances:
            intersections = find_clearance_intersection(
                np.array(lengths), np.array(clearances)
            )
            if intersections:
                for x_intersect in intersections:
                    clearance_lines.append(
                        {
                            'x': x_intersect,
                            'label': label,
                            'config_name': config_name,
                            'color': color,  # Store the color with the line data
                        }
                    )

        all_traces[label] = {
            'x': lengths,
            'y': angles,
            'config_name': config_name,
            'color': color,
        }

    # Add main traces in sorted order
    for label in natsorted(all_traces.keys(), key=lambda x: int(x.split()[1])):
        trace_data = all_traces[label]
        fig.add_trace(
            go.Scatter(
                x=trace_data['x'],
                y=trace_data['y'],
                name=label,
                mode='lines+markers',
                line=dict(color=trace_data['color']),
                marker=dict(color=trace_data['color']),
            )
        )

    # Add "Comprimento Limite" trace for the legend
    fig.add_trace(
        go.Scatter(
            x=[None],  # Dummy x value
            y=[None],  # Dummy y value
            name='Comprimentos Limite',
            mode='lines',
            line=dict(color='black', dash='dash', width=3),
            showlegend=True,
        )
    )

    # Add vertical clearance lines
    for line in clearance_lines:
        fig.add_shape(
            type='line',
            x0=line['x'],
            x1=line['x'],
            y0=-40,
            y1=90,
            line=dict(color=line['color'], width=3, dash='dash'),
        )

    # Update layout
    fig.update_layout(
        # title=dict(
        #     text='Exemplo de Curva Comprimento de Linha vs. Ângulo de Inclinação',
        #     font=dict(size=24),  # Increase title font size
        # ),
        xaxis_title=dict(
            text='Comprimento (m)',
            font=dict(size=28),  # Increase x-axis title font size
        ),
        yaxis_title=dict(
            text='Ângulo (°)',
            font=dict(size=28),  # Increase y-axis title font size
        ),
        xaxis=dict(
            tickfont=dict(size=24)  # Increase x-axis tick label font size
        ),
        yaxis=dict(
            tickfont=dict(size=24)  # Increase y-axis tick label font size
        ),
        legend=dict(
            yanchor='top',
            y=0.99,
            xanchor='left',
            x=0.01,
            font=dict(size=24),  # Increase legend font size
        ),
        hovermode='closest',
        showlegend=True,
    )
    # Save plots
    html_path = os.path.join(output_dir, f'plot_{folder_name}.html')
    fig.write_html(html_path)

    png_path = os.path.join(output_dir, f'plot_{folder_name}.png')
    fig.write_image(png_path, width=1920, height=1080)
