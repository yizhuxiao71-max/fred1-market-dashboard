import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from fredapi import Fred
from datetime import datetime, timedelta

# 网页配置
st.set_page_config(page_title="Kevin's 宏观监测站", layout="wide")

st.title("📊 宏观经济与市场走势监测仪")
st.sidebar.header("控制面板")

# 从 Secrets 获取 API Key
api_key = st.secrets["FRED_API_KEY"]
fred = Fred(api_key=api_key)

# 时间选择器
days = st.sidebar.slider("查看历史天数", min_value=180, max_value=3650, value=1095) # 调大上限到10年以便观察历史
start_date = datetime.now() - timedelta(days=days)

@st.cache_data(ttl=3600)
def get_comprehensive_data(start):
    # 提取数据
    # SP500: 标普, OAS: BAMLH0A0HYM2, VIX: VIXCLS, 10Y2Y: T10Y2Y
    # USRECD: 衰退标志 (1代表衰退, 0代表正常)
    series_map = {
        'SP500': 'SP500',
        'OAS': 'BAMLH0A0HYM2',
        'VIX': 'VIXCLS',
        'YieldCurve': 'T10Y2Y',
        'Recession': 'USRECD'
    }
    
    data_dict = {}
    for name, code in series_map.items():
        data_dict[name] = fred.get_series(code, observation_start=start)
    
    df = pd.DataFrame(data_dict)
    return df.ffill().dropna(subset=['SP500', 'YieldCurve'])

try:
    df = get_comprehensive_data(start_date)

    # 定义一个函数用来添加衰退阴影
    def add_recession_shading(fig, df):
        recession_periods = df[df['Recession'] == 1]
        if not recession_periods.empty:
            # 找到连续衰退的区间
            diff = recession_periods.index.to_series().diff() > pd.Timedelta(days=5)
            starts = recession_periods.index[diff]
            if not recession_periods.index[0] in starts:
                starts = starts.insert(0, recession_periods.index[0])
            
            for start in starts:
                # 简单处理：为每个衰退起点添加一个覆盖层
                fig.add_vrect(
                    x0=start, x1=df.index[-1] if start == starts[-1] else start + pd.Timedelta(days=30),
                    fillcolor="gray", opacity=0.2, line_width=0,
                    layer="below", annotation_text="Recession" if start == starts[0] else ""
                )
        return fig

    # --- 图 1: 标普 500 ---
    st.subheader("1. S&P 500 指数 (背景灰色为历史衰退期)")
    fig_sp = go.Figure()
    fig_sp.add_trace(go.Scatter(x=df.index, y=df['SP500'], name="S&P 500", line=dict(color='#1f77b4', width=2)))
    fig_sp.update_layout(height=350, template="plotly_white", hovermode="x unified")
    st.plotly_chart(add_recession_shading(fig_sp, df), use_container_width=True)

    # --- 图 2: OAS 与 VIX ---
    st.subheader("2. 市场恐慌与信用压力 (OAS vs VIX)")
    fig_multi = go.Figure()
    fig_multi.add_trace(go.Scatter(x=df.index, y=df['OAS'], name="OAS (%)", line=dict(color='#e41a1c')))
    fig_multi.add_trace(go.Scatter(x=df.index, y=df['VIX'], name="VIX", line=dict(color='#4daf4a'), yaxis="y2"))
    fig_multi.update_layout(
        height=350, template="plotly_white", hovermode="x unified",
        yaxis=dict(title="OAS (%)", titlefont=dict(color="#e41a1c"), tickfont=dict(color="#e41a1c")),
        yaxis2=dict(title="VIX", titlefont=dict(color="#4daf4a"), tickfont=dict(color="#4daf4a"), anchor="x", overlaying="y", side="right")
    )
    st.plotly_chart(add_recession_shading(fig_multi, df), use_container_width=True)

    # --- 图 3: 10Y-2Y 利差 ---
    st.subheader("3. 10Y-2Y 美债利差 (跌破0轴即为倒挂)")
    fig_yc = go.Figure()
    fig_yc.add_trace(go.Scatter(x=df.index, y=df['YieldCurve'], name="10Y-2Y Spread", line=dict(color='orange')))
    fig_yc.add_hline(y=0, line_dash="dash", line_color="red") # 零轴
    fig_yc.update_layout(height=300, template="plotly_white", hovermode="x unified", yaxis_title="Spread (%)")
    st.plotly_chart(add_recession_shading(fig_yc, df), use_container_width=True)

except Exception as e:
    st.error(f"数据加载失败: {e}")

st.caption(f"数据来源: FRED | 开发者: Kevin Love (SYSU)")
