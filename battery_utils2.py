# # 定義目標變量
# import numpy as np
# import pandas as pd
# import matplotlib.pyplot as plt
# from matplotlib import cm
# import glob
# from scipy.interpolate import interp1d  # 放在檔案最上面

# def drop_outlier(array, count, bins):
#     index = []
#     range_ = np.arange(1, count, bins)
#     for i in range_[:-1]:
#         array_lim = array[i:i+bins]
#         sigma = np.std(array_lim)
#         mean = np.mean(array_lim)
#         th_max, th_min = mean + sigma*2, mean - sigma*2
#         idx = np.where((array_lim < th_max) & (array_lim > th_min))
#         idx = idx[0] + i
#         index.extend(list(idx))
#     return np.array(index)

# def load_battery_data(name, dir_path):
#     path = [p for p in glob.glob(dir_path + name + '/*.xlsx') if '~$' not in p]
#     dates = [pd.read_excel(p, sheet_name=1)['Date_Time'][0] for p in path]
#     idx = np.argsort(dates)
#     return np.array(path)[idx]

# def process_battery(path_sorted, name, save_path=None):
#     charge_time_list = []
#     charge_voltage_list = []
#     discharge_capacities_per_cycle = []  # 每個cycle總容量，方便後面用
#     health_indicator = []
#     internal_resistance = []
#     CCCT = []
#     CVCT = []
#     count = 0

#     total_cycles = 0
    
#     # 儲存每筆放電資料點，最後輸出csv用
#     discharge_data_points = []

#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)

#         # 建立查詢表(快速用來查 cycle + time 對應的放電容量)
#         lookup_df = df[['Cycle_Index', 'Test_Time(s)', 'Discharge_Capacity(Ah)']]

#         cycles = list(set(df['Cycle_Index']))
#         total_cycles += len(cycles)

#         for c in cycles:
#             df_lim = df[df['Cycle_Index'] == c]

#             # 充電曲線
#             df_c = df_lim[(df_lim['Step_Index'] == 2) | (df_lim['Step_Index'] == 4)]
#             c_v = df_c['Voltage(V)'].values
#             c_t = df_c['Test_Time(s)'].values
#             c_t = c_t - c_t[0]

#             if len(c_v) > 10:
#                 charge_time_list.append(c_t)
#                 charge_voltage_list.append(c_v)

#             # CC / CV 時間計算
#             df_cc = df_lim[df_lim['Step_Index'] == 2]
#             df_cv = df_lim[df_lim['Step_Index'] == 4]
#             if not df_cc.empty and not df_cv.empty:
#                 CCCT.append(np.max(df_cc['Test_Time(s)']) - np.min(df_cc['Test_Time(s)']))
#                 CVCT.append(np.max(df_cv['Test_Time(s)']) - np.min(df_cv['Test_Time(s)']))

#             # 放電階段資料點
#             df_d = df_lim[df_lim['Step_Index'] == 7]
#             d_v = df_d['Voltage(V)'].values
#             d_t = df_d['Test_Time(s)'].values
#             d_im = df_d['Internal_Resistance(Ohm)'].values

#             if len(d_t) > 0:
#                 # 抓該cycle最後一筆放電容量 (用lookup)
#                 last_time = d_t[-1]
#                 last_cap = lookup_df[(lookup_df['Cycle_Index'] == c) & (lookup_df['Test_Time(s)'] == last_time)]
#                 if not last_cap.empty:
#                     total_discharge_capacity = -1 * last_cap['Discharge_Capacity(Ah)'].values[0]
#                 else:
#                     total_discharge_capacity = np.nan
#                 discharge_capacities_per_cycle.append(total_discharge_capacity)

#                 # 計算SoH(用電壓對應容量範圍)
#                 if len(d_v) > 1:
#                     dec = np.abs(d_v - 3.8)
#                     start_idx = np.argmin(dec)
#                     start_cap = lookup_df[(lookup_df['Cycle_Index'] == c) & (lookup_df['Test_Time(s)'] == d_t[start_idx])]
#                     if not start_cap.empty:
#                         start_capacity = start_cap['Discharge_Capacity(Ah)'].values[0]
#                     else:
#                         start_capacity = np.nan

#                     dec = np.abs(d_v - 3.4)
#                     end_idx = np.argmin(dec)
#                     end_cap = lookup_df[(lookup_df['Cycle_Index'] == c) & (lookup_df['Test_Time(s)'] == d_t[end_idx])]
#                     if not end_cap.empty:
#                         end_capacity = end_cap['Discharge_Capacity(Ah)'].values[0]
#                     else:
#                         end_capacity = np.nan

#                     if not np.isnan(start_capacity) and not np.isnan(end_capacity):
#                         health_indicator.append(-1 * (end_capacity - start_capacity))
#                     else:
#                         health_indicator.append(np.nan)
#                 else:
#                     health_indicator.append(np.nan)

#                 internal_resistance.append(np.mean(d_im) if len(d_im) > 0 else np.nan)
#                 count += 1

#                 # 將每個放電時間點資料都存入放電資料點列表 (cycle, time, voltage, discharge_capacity)
#                 for t, v in zip(d_t, d_v):
#                     cap_row = lookup_df[(lookup_df['Cycle_Index'] == c) & (lookup_df['Test_Time(s)'] == t)]
#                     if not cap_row.empty:
#                         cap_val = cap_row['Discharge_Capacity(Ah)'].values[0]
#                     else:
#                         cap_val = np.nan
#                     discharge_data_points.append({
#                         'cycle': c,
#                         'time': t,
#                         'voltage': v,
#                         'discharge_capacity': cap_val
#                     })

#     plot_charging_curves(charge_time_list, charge_voltage_list, name)

#     min_len = min(len(discharge_capacities_per_cycle), len(health_indicator), len(internal_resistance), len(CCCT), len(CVCT))
#     idx = drop_outlier(discharge_capacities_per_cycle[:min_len], count, 40).astype(int)

#     print(f"總 cycle 數: {count}")
#     print(f"成功取得的放電容量數量: {len(discharge_capacities_per_cycle)}")
#     print(f"drop_outlier 保留下來的 idx 長度: {len(idx)}")

#     # 輸出放電資料點CSV(時間-容量-電壓)
#     if save_path is None:
#         save_path = r"C:\Users\1129\Desktop\CALCE_wife\features\CS2_38\features_CS2_38.csv"
#     df_discharge_points = pd.DataFrame(discharge_data_points)
#     df_discharge_points.to_csv(save_path, index=False)
#     print(f"CSV saved at: {save_path}")

#     return pd.DataFrame({
#         'cycle': np.linspace(1, idx.shape[0], idx.shape[0]),
#         'capacity': np.array(discharge_capacities_per_cycle)[:min_len][idx],
#         'SoH': np.array(health_indicator)[:min_len][idx],
#         'resistance': np.array(internal_resistance)[:min_len][idx],
#         'CCCT': np.array(CCCT)[:min_len][idx],
#         'CVCT': np.array(CVCT)[:min_len][idx]
#     })

# def plot_charging_curves(time_list, voltage_list, name):
#     num_curves = len(time_list)
#     colors = cm.Blues_r(np.linspace(0, 1, num_curves))
#     plt.figure(figsize=(10, 6))
#     for i in range(num_curves):
#         plt.plot(time_list[i], voltage_list[i], color=colors[i], linewidth=1)
#     plt.xlabel('Time [s]', fontsize=14)
#     plt.ylabel('Voltage [V]', fontsize=14)
#     plt.title(f'Charging Curve - {name}', fontsize=16)
#     plt.grid(True)
#     sm = plt.cm.ScalarMappable(cmap=cm.Blues_r)
#     sm.set_array([])
#     cbar = plt.colorbar(sm, ticks=[0, 1])
#     cbar.ax.set_yticklabels(['New', 'Aged'], fontsize=12)
#     plt.tight_layout()
#     plt.show()
    
# def plot_discharge_capacity_vs_time(df_discharge_points):
#     plt.figure(figsize=(10,6))
#     cycles = sorted(df_discharge_points['cycle'].unique())
#     colors = cm.Blues_r(np.linspace(0, 1, len(cycles)))

#     for color, cycle in zip(colors, cycles):
#         group = df_discharge_points[df_discharge_points['cycle'] == cycle]
#         t = group['time'].values - group['time'].values[0]
#         cap = group['discharge_capacity'].values
#         plt.plot(t, cap, color=color, alpha=0.8)

#     plt.xlabel('Time [s]', fontsize=14)
#     plt.ylabel('Discharge Capacity [Ah]', fontsize=14)
#     plt.title('Discharge Capacity vs Time', fontsize=16)
#     plt.grid(True)

#     sm = plt.cm.ScalarMappable(cmap=cm.Blues_r)
#     sm.set_array([])
#     cbar = plt.colorbar(sm, ticks=[0, 1])
#     cbar.ax.set_yticklabels(['New', 'Aged'], fontsize=12)

#     plt.tight_layout()
#     plt.show()

# def plot_results(battery, name):
#     # 第一張 Capacity vs Cycle
#     plt.figure(figsize=(8, 5))
#     plt.plot(battery['cycle'], battery['capacity'], 'b:', label='Battery_' + name)
#     plt.xlabel('Cycle')
#     plt.ylabel('Capacity')
#     plt.legend()
#     plt.grid(True)
#     plt.show()

#     # 第二張 SoH vs Cycle (顏色 = Internal Resistance)
#     plt.figure(figsize=(9, 6))
#     plt.scatter(battery['cycle'], battery['SoH'], c=battery['resistance'], cmap='magma', s=10)
#     cbar = plt.colorbar()
#     cbar.set_label('Internal Resistance (Ohm)', fontsize=14, rotation=-90, labelpad=20)
#     plt.xlabel('Number of Cycles', fontsize=14)
#     plt.ylabel('State of Health', fontsize=14)
#     plt.show()

#     # 第三張 4 個變數對 Cycle 的散佈圖
#     plot_vars = ['capacity', 'resistance', 'CCCT', 'CVCT']
#     plt.figure(figsize=(12, 9))
#     for i, var in enumerate(plot_vars):
#         plt.subplot(2, 2, i+1)
#         plt.scatter(battery['cycle'], battery[var], s=10)
#         plt.xlabel('Number of Cycles', fontsize=14)
#         plt.ylabel(var, fontsize=14)
#     plt.tight_layout()
#     plt.show()
# import numpy as np
# import pandas as pd
# import matplotlib.pyplot as plt
# from matplotlib import cm
# import glob
# from scipy.interpolate import interp1d

# def drop_outlier(array, count, bins):
#     index = []
#     range_ = np.arange(1, count, bins)
#     for i in range_[:-1]:
#         array_lim = array[i:i+bins]
#         sigma = np.std(array_lim)
#         mean = np.mean(array_lim)
#         th_max, th_min = mean + sigma*2, mean - sigma*2
#         idx = np.where((array_lim < th_max) & (array_lim > th_min))
#         idx = idx[0] + i
#         index.extend(list(idx))
#     return np.array(index)

# def load_battery_data(name, dir_path):
#     path = [p for p in glob.glob(dir_path + name + '/*.xlsx') if '~$' not in p]
#     dates = [pd.read_excel(p, sheet_name=1)['Date_Time'][0] for p in path]
#     idx = np.argsort(dates)
#     return np.array(path)[idx]

# def process_battery(path_sorted, name):
#     charge_time_list = []
#     charge_voltage_list = []
#     discharge_capacities = []
#     health_indicator = []
#     internal_resistance = []
#     CCCT = []
#     CVCT = []
#     count = 0

#     total_cycles = 0
    
#     # 新增：用來存放原始放電數據詳細點的列表
#     discharge_data_points = []

#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)
#         cycles = list(set(df['Cycle_Index']))
#         total_cycles += len(cycles)

#     print(f"所有檔案的 Cycle_Index 總長度: {total_cycles}")

#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)
#         cycles = list(set(df['Cycle_Index']))

#         for c in cycles:
#             df_lim = df[df['Cycle_Index'] == c]

#             # Charging
#             df_c = df_lim[(df_lim['Step_Index'] == 2) | (df_lim['Step_Index'] == 4)]
#             c_v = df_c['Voltage(V)'].values
#             c_t = df_c['Test_Time(s)'].values
#             c_t = c_t - c_t[0]

#             if len(c_v) > 10:
#                 charge_time_list.append(c_t)
#                 charge_voltage_list.append(c_v)

#             # CC / CV
#             df_cc = df_lim[df_lim['Step_Index'] == 2]
#             df_cv = df_lim[df_lim['Step_Index'] == 4]
#             if not df_cc.empty and not df_cv.empty:
#                 CCCT.append(np.max(df_cc['Test_Time(s)']) - np.min(df_cc['Test_Time(s)']))
#                 CVCT.append(np.max(df_cv['Test_Time(s)']) - np.min(df_cv['Test_Time(s)']))

#             # Discharging
#             df_d = df_lim[df_lim['Step_Index'] == 7]
#             d_v = df_d['Voltage(V)'].values
#             d_c = df_d['Current(A)'].values
#             d_t = df_d['Test_Time(s)'].values
#             d_im = df_d['Internal_Resistance(Ohm)'].values

#             # 新增：取得原始放電容量
#             d_capacity = df_d['Discharge_Capacity(Ah)'].values if 'Discharge_Capacity(Ah)' in df_d.columns else np.full(len(df_d), np.nan)

#             # 收集逐點放電資料，對應 cycle/time/voltage/capacity
#             for tt, vv, cc in zip(d_t, d_v, d_capacity):
#                 discharge_data_points.append({
#                     'cycle': c,
#                     'time': tt,
#                     'voltage': vv,
#                     'discharge_capacity': cc
#                 })

#             if len(d_t) > 1 and len(d_c) > 1:
#                 time_diff = np.diff(d_t)
#                 d_c_vals = d_c[1:]  # 對齊長度
                
#                 if len(time_diff) == 0 or len(d_c_vals) == 0:
#                     continue

#                 discharge_capacity = time_diff * d_c_vals / 3600

#                 if len(discharge_capacity) == 0:
#                     continue

#                 discharge_capacity_cumsum = [np.sum(discharge_capacity[:n]) for n in range(len(discharge_capacity))]
#                 discharge_capacities.append(-1 * discharge_capacity_cumsum[-1])

#                 # SoH計算
#                 if len(discharge_capacity_cumsum) > 1:
#                     dec = np.abs(d_v - 3.8)[1:]
#                     start = np.array(discharge_capacity_cumsum)[np.argmin(dec)]
#                     dec = np.abs(d_v - 3.4)[1:]
#                     end = np.array(discharge_capacity_cumsum)[np.argmin(dec)]
#                     health_indicator.append(-1 * (end - start))
#                 else:
#                     health_indicator.append(np.nan)

#                 internal_resistance.append(np.mean(d_im))
#                 count += 1

#     plot_charging_curves(charge_time_list, charge_voltage_list, name)

#     min_len = min(len(discharge_capacities), len(health_indicator), len(internal_resistance), len(CCCT), len(CVCT))
#     idx = drop_outlier(discharge_capacities[:min_len], count, 40).astype(int)
#     print(f"總 cycle 數: {count}")
#     print(f"成功取得的放電容量數量: {len(discharge_capacities)}")
#     print(f"drop_outlier 保留下來的 idx 長度: {len(idx)}")

#     # 對放電容量、SOH等依 idx 篩選
#     discharge_capacities_filtered = np.array(discharge_capacities)[idx]
#     health_indicator_filtered = np.array(health_indicator)[:min_len][idx]
#     internal_resistance_filtered = np.array(internal_resistance)[:min_len][idx]
#     CCCT_filtered = np.array(CCCT)[:min_len][idx]
#     CVCT_filtered = np.array(CVCT)[:min_len][idx]

#     # 儲存充電曲線資料
#     charge_time_list_filtered = [charge_time_list[i] for i in idx if i < len(charge_time_list)]
#     charge_voltage_list_filtered = [charge_voltage_list[i] for i in idx if i < len(charge_voltage_list)]

#     charge_data = []
#     for cycle_idx, (t_arr, v_arr) in enumerate(zip(charge_time_list_filtered, charge_voltage_list_filtered), start=1):
#         for t, v in zip(t_arr, v_arr):
#             charge_data.append({
#                 'cycle': cycle_idx,
#                 'time': t,
#                 'voltage': v,
#                 'discharge_capacity': np.nan  # 充電曲線沒有容量資料，設NaN
#             })

#     # 將放電詳細點資料也轉成 DataFrame
#     df_discharge_points = pd.DataFrame(discharge_data_points)

#     # 因為 discharge_data_points 是所有cycle所有時間點，不一定只剩下drop_outlier後的cycle，
#     # 你可以自己用條件過濾需要的 cycle，如果要過濾，舉例：
#     valid_cycles = set(np.array(discharge_capacities).argsort()[:min_len][idx]) + 1
#     df_discharge_filtered = df_discharge_points[df_discharge_points['cycle'].isin(valid_cycles)]

#     # 合併充電和放電資料，方便一次輸出
#     df_all = pd.concat([pd.DataFrame(charge_data), df_discharge_filtered], ignore_index=True)

#     save_path = r"C:\Users\1129\Desktop\CALCE_wife\features\CS2_38\features_CS2_38.csv"
#     df_all.to_csv(save_path, index=False)
#     print(f"已儲存充放電曲線資料於: {save_path}")

#     return pd.DataFrame({
#         'cycle': np.linspace(1, len(idx), len(idx)),
#         'capacity': discharge_capacities_filtered,
#         'SoH': health_indicator_filtered,
#         'resistance': internal_resistance_filtered,
#         'CCCT': CCCT_filtered,
#         'CVCT': CVCT_filtered
#     })

# def plot_charging_curves(time_list, voltage_list, name):
#     num_curves = len(time_list)
#     colors = cm.Blues_r(np.linspace(0, 1, num_curves))
#     plt.figure(figsize=(10, 6))
#     for i in range(num_curves):
#         plt.plot(time_list[i], voltage_list[i], color=colors[i], linewidth=1)
#     plt.xlabel('Time [s]', fontsize=14)
#     plt.ylabel('Voltage [V]', fontsize=14)
#     plt.title(f'Charging Curve - {name}', fontsize=16)
#     plt.grid(True)
#     sm = plt.cm.ScalarMappable(cmap=cm.Blues_r)
#     sm.set_array([])
#     cbar = plt.colorbar(sm, ticks=[0, 1])
#     cbar.ax.set_yticklabels(['New', 'Aged'], fontsize=12)
#     plt.tight_layout()
#     plt.show()

# def plot_results(battery, name):
#     plt.plot(battery['cycle'], battery['capacity'], 'b:', label='Battery_' + name)
#     plt.xlabel('Cycle')
#     plt.ylabel('Capacity')
#     plt.legend()
#     plt.grid(True)
#     plt.show()

#     plt.figure(figsize=(9,6))
#     plt.scatter(battery['cycle'], battery['SoH'], c=battery['resistance'], cmap='magma', s=10)
#     cbar = plt.colorbar()
#     cbar.set_label('Internal Resistance (Ohm)', fontsize=14, rotation=-90, labelpad=20)
#     plt.xlabel('Number of Cycles', fontsize=14)
#     plt.ylabel('State of Health', fontsize=14)
#     plt.show()

#     plt.figure(figsize=(12,9))
#     names = ['capacity', 'resistance', 'CCCT', 'CVCT']
#     for i in range(4):
#         plt.subplot(2, 2, i+1)
#         plt.scatter(battery['cycle'], battery[names[i]], s=10)
#         plt.xlabel('Number of Cycles', fontsize=14)
#         plt.ylabel(names[i], fontsize=14)
#     plt.tight_layout()
#     plt.show()



# import numpy as np
# import pandas as pd
# import matplotlib.pyplot as plt
# from matplotlib import cm
# import glob
# from scipy.interpolate import interp1d  # 放在檔案最上面

# def drop_outlier(array, count, bins):
#     index = []
#     range_ = np.arange(1, count, bins)
#     for i in range_[:-1]:
#         array_lim = array[i:i+bins]
#         sigma = np.std(array_lim)
#         mean = np.mean(array_lim)
#         th_max, th_min = mean + sigma*2, mean - sigma*2
#         idx = np.where((array_lim < th_max) & (array_lim > th_min))
#         idx = idx[0] + i
#         index.extend(list(idx))
#     return np.array(index)

# def load_battery_data(name, dir_path):
#     path = [p for p in glob.glob(dir_path + name + '/*.xlsx') if '~$' not in p]
#     dates = [pd.read_excel(p, sheet_name=1)['Date_Time'][0] for p in path]
#     idx = np.argsort(dates)
#     return np.array(path)[idx]

# def process_battery(path_sorted, name):
#     charge_time_list = []
#     charge_voltage_list = []
#     discharge_capacities = []
#     health_indicator = []
#     internal_resistance = []
#     CCCT = []
#     CVCT = []
#     cycle_time_list = []  # 新增，用來存每個 cycle 的總時間
#     count = 0

#     total_cycles = 0
#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)
#         cycles = list(set(df['Cycle_Index']))
#         total_cycles += len(cycles)

#     print(f"所有檔案的 Cycle_Index 總長度: {total_cycles}")

#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)
#         cycles = list(set(df['Cycle_Index']))

#         for c in cycles:
#             df_lim = df[df['Cycle_Index'] == c]

#             # 計算單個 cycle 的總時間（非累加）
#             total_time = df_lim['Test_Time(s)'].max() - df_lim['Test_Time(s)'].min()
#             cycle_time_list.append(total_time)

#             # Charging
#             df_c = df_lim[(df_lim['Step_Index'] == 2) | (df_lim['Step_Index'] == 4)]
#             c_v = df_c['Voltage(V)'].values
#             c_t = df_c['Test_Time(s)'].values
#             c_t = c_t - c_t[0]

#             if len(c_v) > 10:
#                 charge_time_list.append(c_t)
#                 charge_voltage_list.append(c_v)

#             # CC / CV
#             df_cc = df_lim[df_lim['Step_Index'] == 2]
#             df_cv = df_lim[df_lim['Step_Index'] == 4]
#             if not df_cc.empty and not df_cv.empty:
#                 CCCT.append(np.max(df_cc['Test_Time(s)']) - np.min(df_cc['Test_Time(s)']))
#                 CVCT.append(np.max(df_cv['Test_Time(s)']) - np.min(df_cv['Test_Time(s)']))

#             # Discharging
#             df_d = df_lim[df_lim['Step_Index'] == 7]
#             d_v = df_d['Voltage(V)']
#             d_c = df_d['Current(A)']
#             d_t = df_d['Test_Time(s)']
#             d_im = df_d['Internal_Resistance(Ohm)']

#             if len(d_t) > 1 and len(d_c) > 1:
#                 time_diff = np.diff(d_t.values)
#                 d_c_vals = d_c.values[1:]

#                 if len(time_diff) == 0 or len(d_c_vals) == 0:
#                     continue

#                 discharge_capacity = time_diff * d_c_vals / 3600
#                 if len(discharge_capacity) == 0:
#                     continue

#                 discharge_capacity = [np.sum(discharge_capacity[:n]) for n in range(len(discharge_capacity))]
#                 discharge_capacities.append(-1 * discharge_capacity[-1])

#                 if len(discharge_capacity) > 1:
#                     dec = np.abs(np.array(d_v) - 3.8)[1:]
#                     start = np.array(discharge_capacity)[np.argmin(dec)]
#                     dec = np.abs(np.array(d_v) - 3.4)[1:]
#                     end = np.array(discharge_capacity)[np.argmin(dec)]
#                     health_indicator.append(-1 * (end - start))
#                 else:
#                     health_indicator.append(np.nan)

#                 internal_resistance.append(np.mean(d_im))
#                 count += 1

#     plot_charging_curves(charge_time_list, charge_voltage_list, name)

#     min_len = min(len(discharge_capacities), len(health_indicator), len(internal_resistance), len(CCCT), len(CVCT), len(cycle_time_list))
#     idx = drop_outlier(discharge_capacities[:min_len], count, 40).astype(int)

#     print(f"總 cycle 數: {count}")
#     print(f"成功取得的放電容量數量: {len(discharge_capacities)}")
#     print(f"drop_outlier 保留下來的 idx 長度: {len(idx)}")

#     return pd.DataFrame({
#         'cycle': np.linspace(1, idx.shape[0], idx.shape[0]),
#         'capacity': np.array(discharge_capacities)[:min_len][idx],
#         'SoH': np.array(health_indicator)[:min_len][idx],
#         'resistance': np.array(internal_resistance)[:min_len][idx],
#         'CCCT': np.array(CCCT)[:min_len][idx],
#         'CVCT': np.array(CVCT)[:min_len][idx],
#         'Time(s)': np.array(cycle_time_list)[:min_len][idx]  # 新增的時間欄位
#     })


# def plot_charging_curves(time_list, voltage_list, name):
#     num_curves = len(time_list)
#     colors = cm.Blues_r(np.linspace(0, 1, num_curves))
#     plt.figure(figsize=(10, 6))
#     for i in range(num_curves):
#         plt.plot(time_list[i], voltage_list[i], color=colors[i], linewidth=1)
#     plt.xlabel('Time [s]', fontsize=14)
#     plt.ylabel('Voltage [V]', fontsize=14)
#     plt.title(f'Charging Curve - {name}', fontsize=16)
#     plt.grid(True)
#     sm = plt.cm.ScalarMappable(cmap=cm.Blues_r)
#     sm.set_array([])
#     cbar = plt.colorbar(sm, ticks=[0, 1])
#     cbar.ax.set_yticklabels(['New', 'Aged'], fontsize=12)
#     plt.tight_layout()
#     plt.show()

# def plot_results(battery, name):
#     plt.plot(battery['cycle'], battery['capacity'], 'b:', label='Battery_' + name)
#     plt.xlabel('Cycle')
#     plt.ylabel('Capacity')
#     plt.legend()
#     plt.grid(True)
#     plt.show()

#     plt.figure(figsize=(9,6))
#     plt.scatter(battery['cycle'], battery['SoH'], c=battery['resistance'], cmap='magma', s=10)
#     cbar = plt.colorbar()
#     cbar.set_label('Internal Resistance (Ohm)', fontsize=14, rotation=-90, labelpad=20)
#     plt.xlabel('Number of Cycles', fontsize=14)
#     plt.ylabel('State of Health', fontsize=14)
#     plt.show()

#     plt.figure(figsize=(12,9))
    
#     names = ['capacity', 'resistance', 'CCCT', 'CVCT']
#     for i in range(4):
#         plt.subplot(2, 2, i+1)
#         plt.scatter(battery['cycle'], battery[names[i]], s=10)
#         plt.xlabel('Number of Cycles', fontsize=14)
#         plt.ylabel(names[i], fontsize=14)
#     plt.tight_layout()
#     plt.show()

import numpy as np
import pandas as pd
import glob
from scipy.interpolate import interp1d
import os

def drop_outlier(array, count, bins):
    index = []
    range_ = np.arange(1, count, bins)
    for i in range_[:-1]:
        array_lim = array[i:i+bins]
        sigma = np.std(array_lim)
        mean = np.mean(array_lim)
        th_max, th_min = mean + sigma*2, mean - sigma*2
        idx = np.where((array_lim < th_max) & (array_lim > th_min))
        idx = idx[0] + i
        index.extend(list(idx))
    return np.array(index)

def load_battery_data(name, dir_path):
    path = [p for p in glob.glob(os.path.join(dir_path, name, '*.xlsx')) if '~$' not in p]
    dates = [pd.read_excel(p, sheet_name=1)['Date_Time'][0] for p in path]
    idx = np.argsort(dates)
    return np.array(path)[idx]

# 昨天弄到這
# def process_battery_and_update_features(path_sorted, name, features_file):
#     cycle_time_list = []
#     discharge_capacities = []
#     health_indicator = []
#     internal_resistance = []
#     CCCT = []
#     CVCT = []
#     count = 0

#     total_cycles = 0
#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)
#         cycles = list(set(df['Cycle_Index']))
#         total_cycles += len(cycles)

#     print(f"所有檔案的 Cycle_Index 總長度: {total_cycles}")

#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)
#         cycles = list(set(df['Cycle_Index']))

#         for c in cycles:
#             df_lim = df[df['Cycle_Index'] == c]

#             # 計算單個 cycle 的總時間
#             total_time = df_lim['Test_Time(s)'].max() - df_lim['Test_Time(s)'].min()
#             cycle_time_list.append(total_time)

#             # CC / CV
#             df_cc = df_lim[df_lim['Step_Index'] == 2]
#             df_cv = df_lim[df_lim['Step_Index'] == 4]
#             if not df_cc.empty and not df_cv.empty:
#                 CCCT.append(np.max(df_cc['Test_Time(s)']) - np.min(df_cc['Test_Time(s)']))
#                 CVCT.append(np.max(df_cv['Test_Time(s)']) - np.min(df_cv['Test_Time(s)']))

#             # Discharging
#             df_d = df_lim[df_lim['Step_Index'] == 7]
#             d_v = df_d['Voltage(V)']
#             d_c = df_d['Current(A)']
#             d_t = df_d['Test_Time(s)']
#             d_im = df_d['Internal_Resistance(Ohm)']

#             if len(d_t) > 1 and len(d_c) > 1:
#                 time_diff = np.diff(d_t.values)
#                 d_c_vals = d_c.values[1:]

#                 if len(time_diff) == 0 or len(d_c_vals) == 0:
#                     continue

#                 discharge_capacity = time_diff * d_c_vals / 3600
#                 if len(discharge_capacity) == 0:
#                     continue

#                 discharge_capacity = [np.sum(discharge_capacity[:n]) for n in range(len(discharge_capacity))]
#                 discharge_capacities.append(-1 * discharge_capacity[-1])

#                 if len(discharge_capacity) > 1:
#                     dec = np.abs(np.array(d_v) - 3.8)[1:]
#                     start = np.array(discharge_capacity)[np.argmin(dec)]
#                     dec = np.abs(np.array(d_v) - 3.4)[1:]
#                     end = np.array(discharge_capacity)[np.argmin(dec)]
#                     health_indicator.append(-1 * (end - start))
#                 else:
#                     health_indicator.append(np.nan)

#                 internal_resistance.append(np.mean(d_im))
#                 count += 1

#     min_len = min(len(discharge_capacities), len(health_indicator),
#                   len(internal_resistance), len(CCCT), len(CVCT), len(cycle_time_list))
#     idx = drop_outlier(discharge_capacities[:min_len], count, 40).astype(int)
#     #這是累積時間改法
#     cycle_durations = []  # 單個cycle時間長度清單
#     for p in path_sorted:
#         df = pd.read_excel(p, sheet_name=1)
#         cycles = sorted(list(set(df['Cycle_Index'])))

#         for c in cycles:
#             df_lim = df[df['Cycle_Index'] == c]
#             total_time = df_lim['Test_Time(s)'].max() - df_lim['Test_Time(s)'].min()
#             cycle_durations.append(total_time)

#     # 計算累積時間
#     cumulative_times = np.cumsum(cycle_durations)

#     # 計算 Time(s) 每一次一個時間
#     # times = np.array(cycle_time_list)[:min_len][idx]
#     times = cumulative_times[:min_len][idx]

#     # 讀取 features CSV
#     if not os.path.exists(features_file):
#         print(f"⚠ 找不到 features 檔案: {features_file}")
#         return times

#     df_features = pd.read_csv(features_file)

#     # 對齊長度
#     min_len = min(len(df_features), len(times))
#     df_features = df_features.iloc[:min_len].copy()
#     df_features["Time(s)"] = times[:min_len]

#     # 另存成新檔（避免覆蓋原檔）
#     new_file = features_file.replace(".csv", "_with_time.csv")
#     df_features.to_csv(new_file, index=False)

#     print(f"✅ 已更新並輸出: {new_file}")
#     return times


def process_battery_and_update_features(path_sorted, name, features_file):
    # 儲存每個 cycle 單次時長
    cycle_durations = []

    # 讀取所有 cycle 的時間長度
    for p in path_sorted:
        df = pd.read_excel(p, sheet_name=1)
        cycles = sorted(list(set(df['Cycle_Index'])))

        for c in cycles:
            df_lim = df[df['Cycle_Index'] == c]
            total_time = df_lim['Test_Time(s)'].max() - df_lim['Test_Time(s)'].min()
            cycle_durations.append(total_time)

    # 計算累積時間軸（Time [s]）
    cumulative_times = np.cumsum(cycle_durations)

    # 讀取 features CSV
    if not os.path.exists(features_file):
        print(f"⚠ 找不到 features 檔案: {features_file}")
        return None

    df_features = pd.read_csv(features_file)

    # 對齊長度（避免越界）
    min_len = min(len(df_features), len(cumulative_times))
    df_features = df_features.iloc[:min_len].copy()

    # 將累積時間寫入 features
    df_features["Time(s)"] = cumulative_times[:min_len]

    # 輸出新的檔案（避免覆蓋原檔）
    new_file = features_file.replace(".csv", "_with_time.csv")
    df_features.to_csv(new_file, index=False)
    print(f"✅ 已更新並輸出: {new_file}")

    # 回傳時間序列方便畫圖用
    return cumulative_times[:min_len]



# # === 主程式 ===
# if __name__ == "__main__":
#     raw_data_dir = r"C:\Users\1129\Desktop\CALCE_wife\dataset\CS2_38"
#     feature_csv = r"C:\Users\1129\Desktop\CALCE_wife\dataset\CS_38_features\features_CS2_38_3.csv"

#     # 讀取原始資料
#     path_sorted = load_battery_data("", raw_data_dir)
#     time_column = extract_time_column(path_sorted)

#     # 讀取特徵資料集
#     df_features = pd.read_csv(feature_csv)

#     # 新增 Time(s) 欄位（假設順序對齊）
#     if len(df_features) == len(time_column):
#         df_features["Time(s)"] = time_column
#     else:
#         raise ValueError(f"特徵資料集筆數 {len(df_features)} 與 Time(s) 筆數 {len(time_column)} 不一致！")

#     # 存回 CSV
#     df_features.to_csv(feature_csv.replace(".csv", "_with_time.csv"), index=False)
#     print("已新增 Time(s) 欄位並輸出完成！")
