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

# 时间选择器 - 增加到 15 年，以便看清历史周期
days = st.sidebar.slider("查看历史天数", min_value=180, max_value=5475, value=1095)
start_date = datetime.now() - timedelta(days=days)

@st.cache_data(ttl=3600)
def get_comprehensive_data(start):
    # 提取核心指标
    series_map = {
        'SP500': 'SP500',           # 标普500
        'OAS': 'BAMLH0A0HYM2',      # 高收益债利差
        'VIX': 'VIXCLS',            # 恐慌指数
        'YieldCurve': 'T10Y2Y',     # 10Y-2Y利差
        'Recession': 'USRECD'       # 衰退标志
    }
    
    data_dict = {}
    for name, code in series_map.items():
        data_dict[name] = fred.get_series(code, observation_start=start)
    
    df = pd.DataFrame(data_dict)
    # 填充缺失值
    return df.ffill().dropna(subset=['SP500', 'YieldCurve'])

try:
    df = get_comprehensive_data(start_date)

    # 绘制带阴影的图表函数
    def create_plot(df, y_col, title, y_label, color, h_line=None):
        fig = go.Figure()
        
        # 添加主曲线
        fig.add_trace(go.Scatter(x=df.index, y=df[y_col], name=title, line=dict(color=color, width=2)))
        
        # 添加衰退阴影 (Recession Shading)
        recession_df = df[df['Recession'] == 1]
        if not recession_df.empty:
            # 识别连续的衰退区间
            recession_df['group'] = (recession_df.index.to_series().diff() > pd.Timedelta(days=31)).cumsum()
            for _, group in recession_df.groupby('group'):
                fig.add_vrect(
                    x0=group.index[0], x1=group.index[-1],
                    fillcolor="gray", opacity=0.2, line_width=0,
                    layer="below"
                )
        
        # 零线支持
        if h_line is not None:
            fig.add_hline(y=h_line, line_dash="dash", line_color="red")

        fig.update_layout(
            title=title,
            height=350,
            template="plotly_white",
            hovermode="x unified",
            yaxis=dict(title=y_label) # 统一使用简化的 title 属性，避开 titlefont 报错
        )
        return fig

    # --- 图 1: 标普 500 ---
    st.subheader("1. 标普 500 指数 (背景灰色为衰退期)")
    st.plotly_chart(create_plot(df, 'SP500', 'S&P 500', 'Index', '#1f77b4'), use_container_width=True)

    # --- 图 2: OAS 与 VIX (特殊处理双轴) ---
    st.subheader("2. 市场压力测试 (OAS vs VIX)")
    fig_multi = go.Figure()
    fig_multi.add_trace(go.Scatter(x=df.index, y=df['OAS'], name="OAS (%)", line=dict(color='#e41a1c')))
    fig_multi.add_trace(go.Scatter(x=df.index, y=df['VIX'], name="VIX", line=dict(color='#4daf4a'), yaxis="y2"))
    
    # 同样添加阴影
    recession_df = df[df['Recession'] == 1]
    if not recession_df.empty:
        recession_df['group'] = (recession_df.index.to_series().diff() > pd.Timedelta(days=31)).cumsum()
        for _, group in recession_df.groupby('group'):
            fig_multi.add_vrect(x0=group.index[0], x1=group.index[-1], fillcolor="gray", opacity=0.2, line_width=0, layer="below")

    fig_multi.update_layout(
        height=400, template="plotly_white", hovermode="x unified",
        yaxis=dict(title="OAS (%)", title_font=dict(color="#e41a1c"), tickfont=dict(color="#e41a1c")),
        yaxis2=dict(title="VIX", title_font=dict(color="#4daf4a"), tickfont=dict(color="#4daf4a"), anchor="x", overlaying="y", side="right")
    )
    st.plotly_chart(fig_multi, use_container_width=True)

    # --- 图 3: 10Y-2Y 利差 ---
    st.subheader("3. 经济先行指标：10Y-2Y 美债利差")
    st.plotly_chart(create_plot(df, 'YieldCurve', '10Y-2Y Spread', 'Spread (%)', 'orange', h_line=0), use_container_width=True)

except Exception as e:
    st.error(f"分析引擎报错: {e}")

st.caption(f"数据实时提取自 FRED | 开发者: Kevin Love (中山大学)")
