import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(page_title="주식 대시보드", page_icon="📈", layout="wide")

STOCKS = {
    "삼성전자": "005930.KS",
    "Apple": "AAPL",
    "Microsoft": "MSFT",
    "NVIDIA": "NVDA",
    "Google": "GOOGL",
    "Amazon": "AMZN",
    "Tesla": "TSLA",
    "Meta": "META",
    "SK하이닉스": "000660.KS",
    "NAVER": "035420.KS",
}

st.title("📈 글로벌 주식 대시보드")
st.markdown("국내/해외 주요 10개 종목 실시간 현황")

# 사이드바 설정
st.sidebar.header("설정")
period = st.sidebar.selectbox("기간 선택", ["1mo", "3mo", "6mo", "1y", "2y"], index=1)
selected_stocks = st.sidebar.multiselect(
    "종목 선택",
    list(STOCKS.keys()),
    default=list(STOCKS.keys()),
)

period_label = {"1mo": "1개월", "3mo": "3개월", "6mo": "6개월", "1y": "1년", "2y": "2년"}

@st.cache_data(ttl=300)
def fetch_stock_data(tickers: dict, period: str):
    data = {}
    for name, ticker in tickers.items():
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period=period)
            info = stock.fast_info
            if not hist.empty:
                data[name] = {"hist": hist, "info": info, "ticker": ticker}
        except Exception:
            pass
    return data

with st.spinner("주식 데이터 불러오는 중..."):
    filtered = {k: STOCKS[k] for k in selected_stocks if k in STOCKS}
    stock_data = fetch_stock_data(filtered, period)

if not stock_data:
    st.error("데이터를 불러오지 못했습니다. 인터넷 연결을 확인하세요.")
    st.stop()

# 현재가 요약 카드
st.subheader("📊 종목 현황")
cols = st.columns(5)
items = list(stock_data.items())

for i, (name, data) in enumerate(items):
    hist = data["hist"]
    current = hist["Close"].iloc[-1]
    prev = hist["Close"].iloc[-2] if len(hist) > 1 else current
    change = current - prev
    change_pct = (change / prev) * 100
    color = "🟢" if change >= 0 else "🔴"
    sign = "+" if change >= 0 else ""

    with cols[i % 5]:
        st.metric(
            label=f"{color} {name}",
            value=f"{current:,.2f}",
            delta=f"{sign}{change_pct:.2f}%",
        )

st.divider()

# 주가 추이 차트
st.subheader(f"📉 주가 추이 ({period_label.get(period, period)})")

tab1, tab2 = st.tabs(["개별 차트", "정규화 비교"])

with tab1:
    chart_cols = st.columns(2)
    for i, (name, data) in enumerate(stock_data.items()):
        hist = data["hist"]
        fig = go.Figure()
        fig.add_trace(go.Candlestick(
            x=hist.index,
            open=hist["Open"],
            high=hist["High"],
            low=hist["Low"],
            close=hist["Close"],
            name=name,
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350",
        ))
        fig.update_layout(
            title=name,
            xaxis_rangeslider_visible=False,
            height=300,
            margin=dict(l=10, r=10, t=40, b=10),
        )
        with chart_cols[i % 2]:
            st.plotly_chart(fig, use_container_width=True)

with tab2:
    fig2 = go.Figure()
    for name, data in stock_data.items():
        hist = data["hist"]
        normalized = hist["Close"] / hist["Close"].iloc[0] * 100
        fig2.add_trace(go.Scatter(x=hist.index, y=normalized, mode="lines", name=name))
    fig2.update_layout(
        title="기준가(100) 대비 수익률 비교",
        yaxis_title="수익률 (%)",
        height=500,
        hovermode="x unified",
    )
    st.plotly_chart(fig2, use_container_width=True)

st.divider()

# 거래량 바 차트
st.subheader("📦 평균 거래량")
vol_data = {
    name: data["hist"]["Volume"].mean()
    for name, data in stock_data.items()
}
vol_df = pd.DataFrame(vol_data.items(), columns=["종목", "평균 거래량"])
vol_df = vol_df.sort_values("평균 거래량", ascending=True)
fig3 = px.bar(vol_df, x="평균 거래량", y="종목", orientation="h", color="평균 거래량",
              color_continuous_scale="Blues")
fig3.update_layout(height=350, margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig3, use_container_width=True)

st.divider()

# 상세 데이터 테이블
st.subheader("📋 상세 데이터")
rows = []
for name, data in stock_data.items():
    hist = data["hist"]
    current = hist["Close"].iloc[-1]
    prev = hist["Close"].iloc[-2] if len(hist) > 1 else current
    change_pct = (current - prev) / prev * 100
    high = hist["High"].max()
    low = hist["Low"].min()
    vol = hist["Volume"].mean()
    rows.append({
        "종목": name,
        "현재가": f"{current:,.2f}",
        "등락률": f"{'+' if change_pct>=0 else ''}{change_pct:.2f}%",
        f"기간 최고가": f"{high:,.2f}",
        f"기간 최저가": f"{low:,.2f}",
        "평균 거래량": f"{int(vol):,}",
    })

df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True)

st.caption(f"데이터 출처: Yahoo Finance | 마지막 갱신: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | 캐시 TTL: 5분")
