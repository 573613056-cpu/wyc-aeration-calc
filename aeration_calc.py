import streamlit as st
import math

# 设置页面配置（需要在最开头）
st.set_page_config(page_title="好氧池工艺计算器", page_icon="🌊", layout="centered")

def main():
    st.title("🌊 好氧池工艺与设备选型计算器")
    st.markdown("基于 **有机负荷 (COD)** 与 **硝化负荷 (NH₃-N)** 双重校核的智能计算工具。")
    st.divider()

    # --- 第一部分：人机交互输入区 ---
    st.header("1. 基础水质与水量输入")
    col1, col2, col3 = st.columns(3)
    with col1:
        Q = st.number_input("设计水量 Q (m³/d)", value=3000.0, step=100.0)
    with col2:
        MLSS = st.number_input("污泥浓度 MLSS (mg/L)", value=4000.0, step=500.0)
    with col3:
        H = st.number_input("有效水深 H (m)", value=5.0, step=0.5)

    col4, col5 = st.columns(2)
    with col4:
        cod_in = st.number_input("进水 COD (mg/L)", value=800.0, step=50.0)
        cod_out = st.number_input("出水 COD (mg/L)", value=50.0, step=10.0)
    with col5:
        nh3_in = st.number_input("进水 氨氮 (mg/L)", value=60.0, step=5.0)
        nh3_out = st.number_input("出水 氨氮 (mg/L)", value=5.0, step=1.0)

    st.header("2. 设计参数设定")
    col6, col7 = st.columns(2)
    with col6:
        F_M = st.slider("COD 污泥负荷 (kgCOD/kgMLSS·d)", min_value=0.05, max_value=0.30, value=0.15, step=0.01)
        # 碳化需氧量系数，去除1kg COD所需氧量，通常取 0.5 - 0.6
        a_cod = st.slider("需氧系数 (kgO₂/kgCOD)", min_value=0.4, max_value=0.8, value=0.5, step=0.05)
    with col7:
        K_n = st.slider("硝化负荷 (kgNH₃-N/kgMLSS·d)", min_value=0.01, max_value=0.10, value=0.03, step=0.01)
        # 曝气头氧转移效率，微孔曝气通常为 20% - 30%
        EA = st.slider("曝气器氧转移效率 (%)", min_value=10, max_value=40, value=25, step=1)

    # --- 第二部分：核心计算逻辑 ---
    # 1. 计算去除量 (kg/d)
    delta_cod_kg = Q * (cod_in - cod_out) / 1000
    delta_nh3_kg = Q * (nh3_in - nh3_out) / 1000

    # 2. 计算池容 (取大值)
    # 基于 COD 计算池容: V = Q * ΔCOD / (MLSS * F/M)
    V_cod = delta_cod_kg / ((MLSS / 1000) * F_M) if F_M > 0 else 0
    # 基于 氨氮 计算池容: V = Q * ΔNH3 / (MLSS * K_n)
    V_nh3 = delta_nh3_kg / ((MLSS / 1000) * K_n) if K_n > 0 else 0
    
    # 最终池容 (取大值并考虑10%安全余量)
    V_design = max(V_cod, V_nh3) * 1.1

    # 3. 需氧量与风机计算
    # 去除氨氮的固定理论需氧量为 4.57 kgO2/kgNH3-N
    O2_demand_kg_d = (delta_cod_kg * a_cod) + (delta_nh3_kg * 4.57)
    O2_demand_kg_h = O2_demand_kg_d / 24

    # 标准状态下空气供量 (m3/h) = 需氧量 / (0.21 * 空气密度1.2 * 转移效率)
    air_density = 1.2
    Q_air_h = O2_demand_kg_h / (0.21 * air_density * (EA / 100.0))
    Q_air_min = Q_air_h / 60  # m3/min，风机常用单位

    # 4. 曝气器选型 (假设采用标准微孔曝气盘，单盘通气量约 2.5 m3/h)
    aerator_capacity = 2.5 
    aerator_count = math.ceil(Q_air_h / aerator_capacity)

    # 风机风压估算 (水深 + 1m 管路损耗余量)
    pressure_kpa = (H + 1.0) * 9.8

    # --- 第三部分：结果展示区 ---
    st.divider()
    st.header("📊 计算结果跟踪")

    if V_design <= 0:
        st.warning("请检查输入参数，进水浓度必须大于出水浓度。")
    else:
        st.subheader("1. 池容校核结果")
        st.info(f"👉 **碳化主导池容计算:** {V_cod:.1f} m³ \n\n👉 **硝化主导池容计算:** {V_nh3:.1f} m³")
        st.success(f"📌 **最终设计好氧池容 (含10%余量):** **{V_design:.1f} m³**")
        st.write(f"建议平面尺寸：若水深为 {H} m，则所需占地面积约为 {V_design/H:.1f} m²。")

        st.subheader("2. 核心设备选型参数")
        
        # 使用 metrics 组件进行美观展示
        col_res1, col_res2, col_res3 = st.columns(3)
        col_res1.metric(label="鼓风机额定风量", value=f"{Q_air_min:.1f} m³/min", delta="需氧: 满足硝化+除碳")
        col_res2.metric(label="鼓风机额定风压", value=f"{pressure_kpa:.1f} kPa", delta=f"基于水深 {H}m", delta_color="off")
        col_res3.metric(label="微孔曝气盘数量", value=f"{aerator_count} 个", delta="按单盘通气量2.5m³/h计")

        # 数据追溯展开面板
        with st.expander("点击查看详细的推导追溯数据"):
            st.write(f"- **日去除 COD 量:** {delta_cod_kg:.1f} kg/d")
            st.write(f"- **日去除 氨氮 量:** {delta_nh3_kg:.1f} kg/d")
            st.write(f"- **实际绝对需氧量:** {O2_demand_kg_h:.1f} kgO₂/h")
            st.write(f"- **折算标准状态供气量:** {Q_air_h:.1f} m³/h")

if __name__ == "__main__":
    main()