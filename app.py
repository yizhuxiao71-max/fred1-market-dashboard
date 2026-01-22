import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from fredapi import Fred
from datetime import datetime, timedelta

# 网页配置
st.set_page_config(page_title="Kevin's 宏观监测站", layout="wide")

# 1. 标题与设置
st.title("📊 宏观经济与市场走势监测仪")
st.sidebar.header("控制面板")

# 你的 API Key
# 这样程序运行到这里时，会自动去网页后台的 "Secrets" 找对应的 Key
api_key = st.secrets["FRED_API_KEY"]
fred = Fred(api_key=api_key)

# 时间选择器
days = st.sidebar.slider("查看历史天数", min_value=30, max_value=1095, value=365)
start_date = datetime.now() - timedelta(days=days)

@st.cache_data(ttl=3600)  # 缓存数据，避免重复请求
def get_market_data(start):
    # 提取数据
    # SP500: 标普500, BAMLH0A0HYM2: 高收益债OAS, VIXCLS: VIX指数
    sp500 = fred.get_series('SP500', observation_start=start)
    oas = fred.get_series('BAMLH0A0HYM2', observation_start=start)
    vix = fred.get_series('VIXCLS', observation_start=start)
    
    df = pd.DataFrame({'SP500': sp500, 'OAS': oas, 'VIX': vix})
    return df.ffill().dropna()

try:
    df = get_market_data(start_date)

    # --- 第一部分：标普 500 走势 ---
    st.subheader("1. S&P 500 指数走势")
    fig_sp = go.Figure()
    fig_sp.add_trace(go.Scatter(x=df.index, y=df['SP500'], name="S&P 500", line=dict(color='#1f77b4', width=2.5)))
    fig_sp.update_layout(
        height=400, 
        margin=dict(l=20, r=20, t=20, b=20), 
        hovermode="x unified",
        template="plotly_white"
    )
    st.plotly_chart(fig_sp, use_container_width=True)

    # --- 第二部分：OAS 和 VIX 重叠走势 ---
    st.subheader("2. 市场恐慌与信用压力 (OAS vs VIX)")
    
    fig_multi = go.Figure()
    
    # 添加 OAS (左轴 - 红色)
    fig_multi.add_trace(go.Scatter(x=df.index, y=df['OAS'], name="OAS (信用利差)", line=dict(color='#e41a1c', width=2)))
    
    # 添加 VIX (右轴 - 绿色)
    fig_multi.add_trace(go.Scatter(x=df.index, y=df['VIX'], name="VIX (恐慌指数)", line=dict(color='#4daf4a', width=2), yaxis="y2"))

    # 修正后的双坐标轴布局
    fig_multi.update_layout(
        height=500,
        template="plotly_white",
        yaxis=dict(
            title="OAS (%)", 
            title_font=dict(color="#e41a1c"), 
            tickfont=dict(color="#e41a1c")
        ),
        yaxis2=dict(
            title="VIX", 
            title_font=dict(color="#4daf4a"), 
            tickfont=dict(color="#4daf4a"), 
            anchor="x", 
            overlaying="y", 
            side="right"
        ),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_multi, use_container_width=True)

    # --- 数据预览 ---
    with st.expander("查看原始数据明细"):
        st.write(df.tail(10))

except Exception as e:
    st.error(f"提取数据出错: {e}")

st.caption(f"数据来源: FRED (St. Louis Fed) | 开发者: Kevin Love (SYSU)")