import json
import plotly.graph_objects as go
import os
from natsort import natsorted
import plotly.express as px
import numpy as np
# from scipy.interpolate import interp1d

json_files = [
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0361\results.json',
    # r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0393\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0432\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0512\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0523\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0529\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0553\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0563\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0614\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0662\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0679\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0692\results.json',
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0752\results.json',
]

output_dir = (
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\plots_clearance'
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

    for config_name, config_data in data.items():
        num_buoys = len(config_data['configuration']['buoys'])
        num_weights = len(config_data['configuration']['deadweights'])

        label = config_name.replace('.yml', '')
        if num_buoys > 0:
            buoy_pos = config_data['configuration']['buoys'][0][0]
            label += f" ({num_buoys} buoy{'s' if num_buoys > 1 else ''} at {buoy_pos}m)"
        elif num_weights > 0:
            weight_pos = config_data['configuration']['deadweights'][0][0]
            label += f" ({num_weights} weight{'s' if num_weights > 1 else ''} at {weight_pos}m)"
        else:
            label += ' (base)'

        lengths = []
        angles = []
        clearances = []
        for result in config_data['results']:
            if result['converged'] and result['angle'] is not None:
                lengths.append(result['length'])
                angles.append(result['angle'])
                clearances.append(result['clearance'])

        # Calculate color
        color_value = get_color_scale_value(num_buoys, num_weights, max_items)
        color_index = int(color_value * (len(colors) - 1))
        color = colors[color_index]

        # Find clearance intersection points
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

    # Add main traces
    for label in natsorted(
        all_traces.keys(), key=lambda x: all_traces[x]['config_name']
    ):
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

    # Add clearance intersection vertical lines
    for line in clearance_lines:
        # Add vertical line with matching color
        fig.add_shape(
            type='line',
            x0=line['x'],
            x1=line['x'],
            y0=fig.layout.yaxis.range[0] if fig.layout.yaxis.range else -40,
            y1=fig.layout.yaxis.range[1] if fig.layout.yaxis.range else 90,
            line=dict(
                color=line['color'],  # Use the same color as the configuration
                width=3,  # Increased line thickness
                dash='dash',
            ),
        )

        # Add annotation with matching color
        fig.add_annotation(
            x=line['x'],
            y=fig.layout.yaxis.range[1] if fig.layout.yaxis.range else 90,
            text=f"{line['label']}",
            showarrow=False,
            textangle=-90,
            yshift=10,
            font=dict(
                size=12,  # Increased font size
                color=line['color'],  # Use the same color as the configuration
            ),
        )

    # Update layout
    fig.update_layout(
        title=f'Line Length vs Angle - Case {folder_name}',
        xaxis_title='Length (m)',
        yaxis_title='Angle (degrees)',
        hovermode='closest',
        showlegend=True,
        legend=dict(yanchor='top', y=0.99, xanchor='left', x=0.01),
    )

    # Save plots
    html_path = os.path.join(output_dir, f'plot_{folder_name}.html')
    fig.write_html(html_path)

    png_path = os.path.join(output_dir, f'plot_{folder_name}.png')
    fig.write_image(png_path, width=1920, height=1080)
