import json
import plotly.graph_objects as go
import os
from natsort import natsorted
import plotly.express as px  # Add this import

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

output_dir = r'C:\software\DVCModel\data\studies\CVD1\UEH\vcm_angle\plots'
os.makedirs(output_dir, exist_ok=True)

# Define a color scale function


def get_color_scale_value(num_buoys, num_weights, max_items):
    # Scale from 0 (most weights) to 1 (most buoys)
    if num_buoys == 0 and num_weights == 0:
        return 0.5  # Base case in the middle
    elif num_buoys > 0:
        return 0.5 + (num_buoys / (2 * max_items))
    else:
        return 0.5 - (num_weights / (2 * max_items))


for json_file in json_files:
    with open(json_file, 'r') as f:
        data = json.load(f)

    folder_name = os.path.basename(os.path.dirname(json_file))
    fig = go.Figure()
    all_traces = {}

    # First pass: determine maximum number of items for color scaling
    max_items = 1  # Initialize to 1 to avoid division by zero
    for config_data in data.values():
        num_buoys = len(config_data['configuration']['buoys'])
        num_weights = len(config_data['configuration']['deadweights'])
        max_items = max(max_items, num_buoys, num_weights)

    colors = px.colors.sequential.Viridis  # Changed this line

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
        for result in config_data['results']:
            if result['converged'] and result['angle'] is not None:
                lengths.append(result['length'])
                angles.append(result['angle'])

        # Calculate color based on number of buoys/weights
        color_value = get_color_scale_value(num_buoys, num_weights, max_items)
        color_index = int(color_value * (len(colors) - 1))
        color = colors[color_index]

        all_traces[label] = {
            'x': lengths,
            'y': angles,
            'config_name': config_name,
            'color': color,
        }

    # Add traces in sorted order by color value (optional, makes legend more organized)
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
