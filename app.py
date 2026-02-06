import os
import streamlit as st
import pandas as pd
from FinMind.data import DataLoader
from ta.momentum import RSIIndicator
from ta.trend import SMAIndicator, MACD
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dotenv import load_dotenv
import datetime

# 1. Config & Setup
load_dotenv()
API_TOKEN = os.getenv("FINMIND_API_TOKEN")

st.set_page_config(page_title="台股 AI 導師", page_icon="📈", layout="wide")

st.title("📈 The Mentor AI: 你的台股投資翻譯官")
st.markdown("不用看懂艱澀術語，讓 AI 幫你把數據翻譯成白話文。")

# 2. Sidebar Inputs
st.sidebar.header("設定")
stock_id = st.sidebar.text_input("股票代號", value="2330", max_chars=10)
days_back = st.sidebar.slider("回看天數", 30, 365, 120)

# Calculate date range
end_date = datetime.date.today()
start_date = end_date - datetime.timedelta(days=days_back)
start_str = start_date.strftime("%Y-%m-%d")
end_str = end_date.strftime("%Y-%m-%d")

# 3. Data Fetching
@st.cache_data
def load_stock_data(stock_id, start_date, end_date):
    dl = DataLoader()
    try:
        df = dl.taiwan_stock_daily(
            stock_id=stock_id,
            start_date=start_date,
            end_date=end_date,
            token=API_TOKEN
        )
        return df
    except Exception as e:
        return None

if st.sidebar.button("開始分析"):
    with st.spinner("正在向 FinMind 索取數據並進行解讀..."):
        df = load_stock_data(stock_id, start_str, end_str)

        if df is None or df.empty:
            st.error(f"找不到代號 {stock_id} 的資料，請確認代號是否正確。")
        else:
            # 4. Analysis (Calculate Indicators)
            # Convert to numeric
            df['close'] = pd.to_numeric(df['close'])
            df['max'] = pd.to_numeric(df['max'])
            df['min'] = pd.to_numeric(df['min'])
            df['open'] = pd.to_numeric(df['open'])
            df['Trading_Volume'] = pd.to_numeric(df['Trading_Volume'])

            # RSI (14)
            rsi_indicator = RSIIndicator(close=df["close"], window=14)
            df["RSI"] = rsi_indicator.rsi()

            # SMA (20) - 月線
            sma_indicator = SMAIndicator(close=df["close"], window=20)
            df["SMA_20"] = sma_indicator.sma_indicator()

            # MACD
            macd = MACD(close=df["close"])
            df["MACD"] = macd.macd()
            df["MACD_signal"] = macd.macd_signal()
            df["MACD_diff"] = macd.macd_diff()

            # Get latest values
            latest = df.iloc[-1]
            prev = df.iloc[-2]
            
            # 5. Mentor AI (Translating Data to Plain Language)
            st.header(f"📊 {stock_id} 市場情緒解讀")
            
            col1, col2, col3 = st.columns(3)
            col1.metric("收盤價", f"{latest['close']}", f"{latest['close'] - prev['close']:.2f}")
            col2.metric("RSI 強弱指標", f"{latest['RSI']:.1f}", "市場溫度計")
            col3.metric("MACD 柱狀體", f"{latest['MACD_diff']:.2f}", "動能強弱")
            
            # Mentor Logic
            mentor_comment = ""
            mentor_mood = ""
            
            # RSI Logic
            if latest['RSI'] > 70:
                mentor_mood = "🔥 過熱警告"
                mentor_comment += "**RSI (相對強弱指標) 告訴我們：** 市場現在非常興奮，大家都在搶著買。這時候就像百貨公司週年慶最後一天，價格可能已經偏高，進場要小心「買在山頂」。"
            elif latest['RSI'] < 30:
                mentor_mood = "❄️ 冰點機會"
                mentor_comment += "**RSI (相對強弱指標) 告訴我們：** 市場現在一片死寂，大家都在恐慌拋售。但巴菲特說過「別人恐懼我貪婪」，這時候反而可能是撿便宜的好機會。"
            else:
                mentor_mood = "☁️ 趨勢觀望"
                mentor_comment += "**RSI (相對強弱指標) 告訴我們：** 市場情緒很平穩，不好不壞。這時候適合繼續觀察趨勢方向，不用急著做決定。"

            # SMA Logic
            mentor_comment += "\n\n"
            if latest['close'] > latest['SMA_20']:
                mentor_comment += "**月線 (20MA) 告訴我們：** 股價站在「生命線」之上，代表過去一個月買的人大部分都賺錢，多頭（買方）勢力比較強，趨勢偏向樂觀。"
            else:
                mentor_comment += "**月線 (20MA) 告訴我們：** 股價跌破了「生命線」，代表過去一個月買的人很多都被套牢了，空頭（賣方）壓力比較大，上方有解套賣壓。"

            # MACD Logic
            mentor_comment += "\n\n"
            if latest['MACD_diff'] > 0 and prev['MACD_diff'] <= 0:
                 mentor_comment += "**MACD (指數平滑異同移動平均線) 告訴我們：** 出現「黃金交叉」訊號！短期動能剛轉強，這通常是起漲點的訊號之一，值得關注。"
            elif latest['MACD_diff'] < 0 and prev['MACD_diff'] >= 0:
                 mentor_comment += "**MACD (指數平滑異同移動平均線) 告訴我們：** 出現「死亡交叉」訊號！短期動能轉弱，可能會有一波回檔整理，建議保守操作。"
            elif latest['MACD_diff'] > 0:
                 mentor_comment += "**MACD (指數平滑異同移動平均線) 告訴我們：** 多頭動能持續中，趨勢向上。只要柱狀體維持紅色且沒有明顯縮短，漲勢可能還會持續。"
            else:
                 mentor_comment += "**MACD (指數平滑異同移動平均線) 告訴我們：** 空頭動能持續中，趨勢向下。在柱狀體收斂翻紅之前，建議等待底部訊號出現。"

            st.info(f"### 🤖 AI 導師點評：{mentor_mood}\n\n{mentor_comment}")

            # 6. Charting
            st.subheader("技術分析圖表")
            
            # Create subplots
            fig = make_subplots(rows=3, cols=1, shared_xaxes=True, 
                                vertical_spacing=0.05, row_heights=[0.5, 0.25, 0.25])

            # Candlestick
            fig.add_trace(go.Candlestick(x=df['date'],
                            open=df['open'], high=df['max'],
                            low=df['min'], close=df['close'],
                            name='K線'), row=1, col=1)
            
            # SMA
            fig.add_trace(go.Scatter(x=df['date'], y=df['SMA_20'], 
                                     line=dict(color='orange', width=1), name='月線 (20MA)'), 
                                     row=1, col=1)

            # RSI
            fig.add_trace(go.Scatter(x=df['date'], y=df['RSI'], 
                                     line=dict(color='purple', width=1), name='RSI'), 
                                     row=2, col=1)
            
            # Add RSI levels
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)

            # MACD
            # MACD Histogram colors
            colors = ['green' if val >= 0 else 'red' for val in df['MACD_diff']]
            
            fig.add_trace(go.Bar(x=df['date'], y=df['MACD_diff'],
                                name='MACD 柱狀體', marker_color=colors), row=3, col=1)
            fig.add_trace(go.Scatter(x=df['date'], y=df['MACD'],
                                line=dict(color='blue', width=1), name='DIF'), row=3, col=1)
            fig.add_trace(go.Scatter(x=df['date'], y=df['MACD_signal'],
                                line=dict(color='orange', width=1), name='DEA'), row=3, col=1)

            fig.update_layout(height=800, xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)

else:
    st.info("請在左側輸入股票代號並點擊「開始分析」。")
