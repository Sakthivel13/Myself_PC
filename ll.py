1import pandas as pd
2import matplotlib.pyplot as plt
3from matplotlib.widgets import Slider
4import numpy as np
5
6# Simulate your data (replace this with actual CSV loading)
7np.random.seed(0)
8num_vins = 200
9data = {
10    'longVIN': [f'VIN{i:03}' for i in range(num_vins)],
11    'resultName': ['STAT_REAL_SOC_WERT'] * num_vins,
12    'resultValueStr': np.random.uniform(10, 90, num_vins),
13    'minValueStr': [20] * num_vins,
14    'maxValueStr': [80] * num_vins,
15    'param1': ['X_BSM_1' if i % 2 == 0 else 'X_BSM_2' for i in range(num_vins)]
16}
17df = pd.DataFrame(data)
18
19# Convert numeric columns
20df['resultValueStr'] = pd.to_numeric(df['resultValueStr'], errors='coerce')
21df['minValueStr'] = pd.to_numeric(df['minValueStr'], errors='coerce')
22df['maxValueStr'] = pd.to_numeric(df['maxValueStr'], errors='coerce')
23
24# Filter data
25df = df[df['resultName'] == 'STAT_REAL_SOC_WERT']
26
27# Parameters
28window_size = 30  # How many VINs to show at once
29start_index = 0
30
31# Prepare figure
32fig, ax = plt.subplots(figsize=(12, 6))
33plt.subplots_adjust(bottom=0.25)
34
35# Initial plot
36line_real, = ax.plot(df['longVIN'][:window_size], df['resultValueStr'][:window_size], label='Real SOC', marker='o')
37line_min, = ax.plot(df['longVIN'][:window_size], df['minValueStr'][:window_size], label='Min SOC', linestyle='--')
38line_max, = ax.plot(df['longVIN'][:window_size], df['maxValueStr'][:window_size], label='Max SOC', linestyle='--')
39fill_between = ax.fill_between(df['longVIN'][:window_size], df['minValueStr'][:window_size], df['maxValueStr'][:window_size], color='gray', alpha=0.2)
40
41ax.set_xlabel('longVIN')
42ax.set_ylabel('SOC')
43ax.set_title('Real SOC Trend (Scrollable VIN)')
44ax.legend()
45ax.tick_params(axis='x', rotation=45)
46
47# Slider setup
48ax_slider = plt.axes([0.2, 0.1, 0.6, 0.03])
49vin_slider = Slider(ax_slider, 'Scroll VINs', 0, len(df) - window_size, valinit=start_index, valstep=1)
50
51def update(val):
52    idx = int(vin_slider.val)
53    end = idx + window_size
54
55    x_vals = df['longVIN'].iloc[idx:end]
56    line_real.set_data(x_vals, df['resultValueStr'].iloc[idx:end])
57    line_min.set_data(x_vals, df['minValueStr'].iloc[idx:end])
58    line_max.set_data(x_vals, df['maxValueStr'].iloc[idx:end])
59    
60    # Update fill_between
61    for collection in fill_between:
62        collection.remove()
63    fill_between = ax.fill_between(x_vals, df['minValueStr'].iloc[idx:end], df['maxValueStr'].iloc[idx:end], color='gray', alpha=0.2)
64
65    ax.set_xlim(x_vals.iloc[0], x_vals.iloc[-1])
66    fig.canvas.draw_idle()
67
68vin_slider.on_changed(update)
69plt.show()