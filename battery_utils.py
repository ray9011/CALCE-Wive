import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import cm
import glob
from scipy.signal import savgol_filter

def load_battery_data(name, dir_path):
    # 讀取所有 Excel 檔案並依日期排序
    path = [p for p in glob.glob(dir_path + name + '/*.xlsx') if '~$' not in p]
    dates = [pd.read_excel(p, sheet_name=1)['Date_Time'][0] for p in path]
    idx = np.argsort(dates)
    return np.array(path)[idx]

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter

def process_battery(path_sorted, name, max_cycle=None):
    charge_time_list = []
    charge_voltage_list = []
    charge_capacity_all = []
    cycle_index_all = []

    cycle_counter = 1

    for p in path_sorted:  
        df = pd.read_excel(p, sheet_name=1)

        cycles = sorted(set(df['Cycle_Index'].dropna()))
        for c in cycles:
            df_lim = df[df['Cycle_Index'] == c]
            df_c = df_lim[df_lim['Step_Index'].isin([2, 4])]

            if not df_c.empty:
                c_v = df_c['Voltage(V)'].values
                c_t = df_c['Test_Time(s)'].values
                c_i = df_c['Current(A)'].values

                if len(c_v) > 10:
                    charge_time_list.append(c_t - c_t[0])
                    charge_voltage_list.append(c_v)

                if len(c_t) > 1 and len(c_i) > 1:
                    time_diff = np.diff(c_t)
                    c_i_vals = c_i[1:]  # 對齊 time_diff

                    if len(time_diff) > 0 and len(c_i_vals) > 0:
                        charge_capacity = time_diff * c_i_vals / 3600
                        charge_capacity_total = np.sum(charge_capacity)

                        if not np.isnan(charge_capacity_total):
                            if max_cycle is None or cycle_counter <= max_cycle:
                                charge_capacity_all.append(charge_capacity_total)
                                cycle_index_all.append(cycle_counter)
                                cycle_counter += 1

    print(f"總 cycle 數: {len(set(cycle_index_all))}")

    # === 異常值剃除（以百分位方式）===
    df_capacity = pd.DataFrame({
        'cycle': cycle_index_all,
        'charge_capacity_Ah': charge_capacity_all
    })

    q_low = df_capacity['charge_capacity_Ah'].quantile(0.01)
    q_high = df_capacity['charge_capacity_Ah'].quantile(0.99)
    df_filtered = df_capacity[(df_capacity['charge_capacity_Ah'] >= q_low) & 
                              (df_capacity['charge_capacity_Ah'] <= q_high)]

    # === 平滑化處理 ===
    if len(df_filtered) >= 11:  # window_length 至少要 11 且為奇數
        smoothed_capacity = savgol_filter(df_filtered['charge_capacity_Ah'].values, window_length=11, polyorder=3)
    else:
        smoothed_capacity = df_filtered['charge_capacity_Ah'].values  # 資料太少就不平滑

    plt.figure(figsize=(10, 6))
    plt.plot(df_filtered['cycle'], smoothed_capacity, '-', linewidth=2, label='Smoothed')
    plt.xlabel('Cycle Index', fontsize=12)
    plt.ylabel('Charge Capacity (Ah)', fontsize=12)
    plt.title(f'Charge Capacity vs Cycle Index - {name} (Smoothed)', fontsize=14)
    plt.grid(True)
    plt.tight_layout()
    plt.show()


    # === 回傳結果 ===
    df_result = pd.DataFrame({
        'cycle': df_filtered['cycle'].values,
        'charge_capacity_Ah': smoothed_capacity
    })

    return df_result, {
        "charge_voltage_list": charge_voltage_list,
        "charge_time_list": charge_time_list
    }


def plot_charging_curves(time_list, voltage_list, name):
    num_curves = len(time_list)
    colors = cm.Blues_r(np.linspace(0, 1, num_curves))
    plt.figure(figsize=(10, 6))
    for i in range(num_curves):
        plt.plot(time_list[i], voltage_list[i], color=colors[i], linewidth=1)
    plt.xlabel('Time [s]', fontsize=14)
    plt.ylabel('Voltage [V]', fontsize=14)
    plt.title(f'Charging Curve - {name}', fontsize=16)
    plt.grid(True)
    sm = plt.cm.ScalarMappable(cmap=cm.Blues_r)
    sm.set_array([])
    cbar = plt.colorbar(sm, ticks=[0, 1])
    cbar.ax.set_yticklabels(['New', 'Aged'], fontsize=12)
    plt.tight_layout()
    plt.show()

# def process_battery(path_sorted, name, max_cycle=None):
#     charge_time_list = []
#     charge_voltage_list = []
#     charge_capacity_all = []
#     discharge_capacity_all = []
#     cycle_index_all = []

#     cycle_counter = 1

#     for p in path_sorted:  
#         df = pd.read_excel(p, sheet_name=1)

#         cycles = sorted(set(df['Cycle_Index'].dropna()))
#         for c in cycles:
#             df_lim = df[df['Cycle_Index'] == c]

#             # ➤ 充電資料
#             df_c = df_lim[df_lim['Step_Index'].isin([2, 4])]
#             if not df_c.empty:
#                 c_v = df_c['Voltage(V)'].values
#                 c_t = df_c['Test_Time(s)'].values
#                 c_i = df_c['Current(A)'].values

#                 if len(c_v) > 10:
#                     charge_time_list.append(c_t - c_t[0])
#                     charge_voltage_list.append(c_v)

#                 if len(c_t) > 1 and len(c_i) > 1:
#                     time_diff = np.diff(c_t)
#                     c_i_vals = c_i[1:]  # 對齊 time_diff

#                     if len(time_diff) > 0 and len(c_i_vals) > 0:
#                         charge_capacity = time_diff * c_i_vals / 3600
#                         charge_capacity_total = np.sum(charge_capacity)

#                         if not np.isnan(charge_capacity_total):
#                             if max_cycle is None or cycle_counter <= max_cycle:
#                                 charge_capacity_all.append(charge_capacity_total)

#             # ➤ 放電資料（Step_Index = 7, 8）
#             df_d = df_lim[df_lim['Step_Index'].isin([7, 8])]
#             if not df_d.empty:
#                 d_t = df_d['Test_Time(s)'].values
#                 d_i = df_d['Current(A)'].values

#                 if len(d_t) > 1 and len(d_i) > 1:
#                     time_diff = np.diff(d_t)
#                     d_i_vals = d_i[1:]

#                     if len(time_diff) > 0 and len(d_i_vals) > 0:
#                         discharge_capacity = time_diff * d_i_vals / 3600
#                         discharge_capacity_total = np.sum(discharge_capacity)

#                         if not np.isnan(discharge_capacity_total):
#                             if max_cycle is None or cycle_counter <= max_cycle:
#                                 discharge_capacity_all.append(abs(discharge_capacity_total))  # 用 abs 確保為正
#                                 cycle_index_all.append(cycle_counter)
#                                 cycle_counter += 1

#     print(f"總 cycle 數: {len(set(cycle_index_all))}")

#     # === 建立原始 dataframe ===
#     df_capacity = pd.DataFrame({
#         'cycle': cycle_index_all,
#         'charge_capacity_Ah': charge_capacity_all,
#         'discharge_capacity_Ah': discharge_capacity_all
#     })

#     # === 異常值剃除與平滑處理（charge）===
#     q_low = df_capacity['charge_capacity_Ah'].quantile(0.01)
#     q_high = df_capacity['charge_capacity_Ah'].quantile(0.99)
#     df_filtered = df_capacity[(df_capacity['charge_capacity_Ah'] >= q_low) & 
#                               (df_capacity['charge_capacity_Ah'] <= q_high)]

#     if len(df_filtered) >= 11:
#         charge_smoothed = savgol_filter(df_filtered['charge_capacity_Ah'].values, window_length=11, polyorder=3)
#     else:
#         charge_smoothed = df_filtered['charge_capacity_Ah'].values

#     # === 放電容量也做平滑處理 ===
#     if len(df_filtered) >= 11:
#         discharge_smoothed = savgol_filter(df_filtered['discharge_capacity_Ah'].values, window_length=11, polyorder=3)
#     else:
#         discharge_smoothed = df_filtered['discharge_capacity_Ah'].values

#     # === 畫圖（可以視情況取消）===
#     plt.figure(figsize=(10, 6))
#     plt.plot(df_filtered['cycle'], charge_smoothed, '-', linewidth=2, label='Charge')
#     plt.plot(df_filtered['cycle'], discharge_smoothed, '-', linewidth=2, label='Discharge')
#     plt.xlabel('Cycle Index', fontsize=12)
#     plt.ylabel('Capacity (Ah)', fontsize=12)
#     plt.title(f'Capacity vs Cycle Index - {name} (Smoothed)', fontsize=14)
#     plt.legend()
#     plt.grid(True)
#     plt.tight_layout()
#     plt.show()

#     # === 回傳結果 ===
#     df_result = pd.DataFrame({
#         'cycle': df_filtered['cycle'].values,
#         'charge_capacity_Ah': charge_smoothed,
#         'discharge_capacity_Ah': discharge_smoothed
#     })

#     return df_result, {
#         "charge_voltage_list": charge_voltage_list,
#         "charge_time_list": charge_time_list
#     }



