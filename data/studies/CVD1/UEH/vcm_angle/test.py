import json
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from natsort import natsorted
import plotly.express as px
import numpy as np
from scipy.interpolate import interp1d

json_files = [
    r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\0361\results.json',
]

output_dir = r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\plots_test'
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
        x1, x2 = lengths[idx:idx+2]
        y1, y2 = clearances_adj[idx:idx+2]

        if y1 == y2:
            x_intersect = x1
        else:
            x_intersect = x1 + (-y1 * (x2 - x1) / (y2 - y1))

        intersections.append(x_intersect)

    return intersections


for json_file in json_files:
    with open(json_file, 'r') as f:
        data = json.load(f)

    folder_name = os.path.basename(os.path.dirname(json_file))

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    all_traces = {}
    clearance_lines = []

    # First pass: determine ranges
    max_items = 1
    all_angles = []
    all_clearances = []

    for config_data in data.values():
        num_buoys = len(config_data['configuration']['buoys'])
        num_weights = len(config_data['configuration']['deadweights'])
        max_items = max(max_items, num_buoys, num_weights)

        for result in config_data['results']:
            if result['converged'] and result['angle'] is not None:
                all_angles.append(result['angle'])
                all_clearances.append(result['clearance'])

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
            label += " (base)"

        lengths = []
        angles = []
        clearances = []
        for result in config_data['results']:
            if result['converged'] and result['angle'] is not None:
                lengths.append(result['length'])
                angles.append(result['angle'])
                clearances.append(result['clearance'])

        color_value = get_color_scale_value(num_buoys, num_weights, max_items)
        color_index = int(color_value * (len(colors) - 1))
        color = colors[color_index]

        # Find clearance intersection points
        if lengths and clearances:
            intersections = find_clearance_intersection(
                np.array(lengths),
                np.array(clearances)
            )
            if intersections:
                for x_intersect in intersections:
                    clearance_lines.append({
                        'x': x_intersect,
                        'label': label,
                        'color': color
                    })

        all_traces[label] = {
            'x': lengths,
            'y_angle': angles,
            'y_clearance': clearances,
            'config_name': config_name,
            'color': color,
        }

    # Calculate axis ranges
    angle_range = [min(all_angles), max(all_angles)]
    clearance_range = [min(all_clearances), max(all_clearances)]

    # Add margin to ranges
    angle_margin = (angle_range[1] - angle_range[0]) * 0.1
    clearance_margin = (clearance_range[1] - clearance_range[0]) * 0.1

    angle_range = [angle_range[0] - angle_margin,
                   angle_range[1] + angle_margin]
    clearance_range = [clearance_range[0] - clearance_margin,
                       clearance_range[1] + clearance_margin]

    # Add traces in sorted order
    for label in natsorted(all_traces.keys(), key=lambda x: all_traces[x]['config_name']):
        trace_data = all_traces[label]

        # Add angle trace
        fig.add_trace(
            go.Scatter(
                x=trace_data['x'],
                y=trace_data['y_angle'],
                name=f"{label} (Angle)",
                mode='lines+markers',
                line=dict(color=trace_data['color']),
                marker=dict(color=trace_data['color'])
            ),
            secondary_y=False,
        )

        # Add clearance trace
        fig.add_trace(
            go.Scatter(
                x=trace_data['x'],
                y=trace_data['y_clearance'],
                name=f"{label} (Clearance)",
                mode='lines+markers',
                line=dict(color=trace_data['color'], dash='dot'),
                marker=dict(color=trace_data['color'], symbol='square'),
            ),
            secondary_y=True,
        )

    # Add vertical lines at clearance intersections
    for line in clearance_lines:
        fig.add_shape(
            type="line",
            x0=line['x'],
            x1=line['x'],
            y0=angle_range[0],
            y1=angle_range[1],
            line=dict(
                color=line['color'],
                width=3,
                dash="dash"
            ),
            secondary_y=False,
        )

        # Add annotation
        fig.add_annotation(
            x=line['x'],
            y=angle_range[1],
            text=f"0.5m clearance<br>{line['label']}",
            showarrow=False,
            textangle=-90,
            yshift=10,
            font=dict(
                size=12,
                color=line['color']
            )
        )

    # Add horizontal line at clearance = 0.5
    fig.add_hline(
        y=0.5,
        line_dash="dash",
        line_color="red",
        line_width=2,
        secondary_y=True,
        annotation_text="Minimum Clearance (0.5m)",
        annotation_position="bottom",
        annotation_font_size=12,
        annotation_font_color="red",
    )

    # Update layout
    fig.update_layout(
        title=f'Line Length vs Angle and Clearance - Case {folder_name}',
        xaxis_title='Length (m)',
        hovermode='closest',
        showlegend=True,
        legend=dict(
            yanchor="top",
            y=0.99,
            xanchor="right",
            x=0.99
        )
    )

    # Update yaxes with calculated ranges
    fig.update_yaxes(
        title_text="Angle (degrees)",
        secondary_y=False,
        range=angle_range
    )
    fig.update_yaxes(
        title_text="Clearance (m)",
        secondary_y=True,
        range=clearance_range
    )

    # Save plots
    html_path = os.path.join(output_dir, f'plot_{folder_name}.html')
    fig.write_html(html_path)

    png_path = os.path.join(output_dir, f'plot_{folder_name}.png')
    fig.write_image(png_path, width=1920, height=1080)
