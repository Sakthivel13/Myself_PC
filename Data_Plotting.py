import pandas as pd
import plotly.graph_objects as go
import plotly.io as pio

# Set Plotly renderer for Colab
pio.renderers.default = 'colab'

# Configuration
CSV_PATH = "C:/Users/sri.sakthivel/PED_PROJECT/xml_csv_checking_with_len(xml)_len(csv)/Final_output_debug_false.csv"

def load_data(path):
    df = pd.read_csv(path)
    df = df.dropna(subset=['resultValueStr'])
    df['resultValueStr'] = pd.to_numeric(df['resultValueStr'], errors='coerce')
    df['minValueStr'] = pd.to_numeric(df['minValueStr'], errors='coerce')
    df['maxValueStr'] = pd.to_numeric(df['maxValueStr'], errors='coerce')
    df['longVIN'] = df['longVIN'].astype(str)
    return df

def plot_soc(df):
    df_bsm1 = df[df['param1'] == 'X_BSM_1']
    df_bsm2 = df[df['param1'] == 'X_BSM_2']

    min_value = df['minValueStr'].dropna().iloc[0] if not df['minValueStr'].dropna().empty else None
    max_value = df['maxValueStr'].dropna().iloc[0] if not df['maxValueStr'].dropna().empty else None

    fig = go.Figure()

    if not df_bsm1.empty:
        fig.add_trace(go.Scatter(
            x=df_bsm1['longVIN'],
            y=df_bsm1['resultValueStr'],
            mode='lines',
            name='X_BSM_1',
            line=dict(color='blue')
        ))

    if not df_bsm2.empty:
        fig.add_trace(go.Scatter(
            x=df_bsm2['longVIN'],
            y=df_bsm2['resultValueStr'],
            mode='lines',
            name='X_BSM_2',
            line=dict(color='orange')
        ))

    if min_value is not None:
        fig.add_hline(y=min_value, line=dict(color='green', dash='dash'), annotation_text='Min SOC', annotation_position='bottom left')

    if max_value is not None:
        fig.add_hline(y=max_value, line=dict(color='red', dash='dash'), annotation_text='Max SOC', annotation_position='top left')

    fig.update_layout(
        title="Real SOC Trend by longVIN",
        xaxis_title="longVIN",
        yaxis_title="Real SOC (%)",
        xaxis=dict(
            type='category',
            categoryorder='array',
            categoryarray=df['longVIN'].tolist(),
            rangeslider=dict(visible=True),
        ),
        hovermode='x unified',
        height=1000,
        margin=dict(b=120, t=50),
    )

    fig.show()

def main():
    df = load_data(CSV_PATH)
    if not df.empty:
        plot_soc(df)
    else:
        print("No valid data found.")

main()
