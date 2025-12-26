import os
import ccxt
import pandas as pd
import json
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# API 키 설정
api_key = os.getenv("BINANCE_API_KEY")
secret = os.getenv("BINANCE_SECRET_KEY")

# Binance Futures 거래소 객체 생성
exchange = ccxt.binance({
    'apiKey': api_key,
    'secret': secret,
    'enableRateLimit': True,
    'options': {
        'defaultType': 'future'  # 선물 거래 설정
    }
})

# 15분봉 96개 데이터 가져오기
symbol = 'BTC/USDT'  # 원하는 심볼로 변경 가능
timeframe = '15m'
limit = 96

try:
    # OHLCV 데이터 가져오기
    ohlcv = exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    
    # DataFrame으로 변환
    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms').astype(str)
    
    # JSON 형태로 변수에 저장
    chart_data = {
        'symbol': symbol,
        'timeframe': timeframe,
        'total_count': len(df),
        'start_time': df['datetime'].iloc[0],
        'end_time': df['datetime'].iloc[-1],
        'current_price': float(df['close'].iloc[-1]),
        'data': df.to_dict('records')
    }
    
    # JSON 문자열로 변환
    chart_data_json = json.dumps(chart_data, ensure_ascii=False, indent=2)
    
    print("차트 데이터 수집 완료")
    print(f"심볼: {symbol}, 데이터 개수: {len(df)}개")
    
except Exception as e:
    print(f"에러 발생: {e}")
    chart_data_json = None

# OpenAI에게 차트 데이터 전달하고 분석 요청
if chart_data_json:
    from openai import OpenAI
    
    openai_api_key = os.getenv("OPEN_API_KEY")
    client = OpenAI(api_key=openai_api_key)
    
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": "You are a cryptocurrency trading expert. Analyze market data and respond with 'Long' or 'Short'. Do not use any other characters besides 'Long' and 'Short'."
            },
            {
                "role": "user",
                "content": chart_data_json
            }
        ],
        temperature=1,
        max_completion_tokens=2048
    )
    
    action = response.choices[0].message.content.strip().lower()
    print(f"\nAI 트레이딩 판단: {action}")
    
    # 얼만큼 넣을 건지: 100USDT 계산해서 넣기
    ticker = exchange.fetch_ticker(symbol)
    current_price = ticker['last']
    usdt_amount = 100  # 투자할 USDT 금액
    quantity = usdt_amount / current_price  # 매수할 코인 수량
    
    print(f"\n현재가: {current_price} USDT")
    print(f"투자 금액: {usdt_amount} USDT")
    print(f"주문 수량: {quantity:.6f} BTC")
    
    # 레버리지 설정 (1배 = 레버리지 없음)
    leverage = 1
    exchange.set_leverage(leverage, symbol)
    print(f"레버리지: {leverage}배")
    
    # AI 판단에 따라 포지션 진입
    if action == "long":
        print("\n롱(매수) 포지션 진입 중...")
        order = exchange.create_market_buy_order(symbol, quantity)
        print(f"주문 완료: {order}")
        
        # 진입가: 현재가
        entry_price = current_price
        
        # 손절은 진입가의 0.5% 하락, 익절은 0.5% 상승
        stop_loss_price = entry_price * 0.995  # 0.5% 하락
        take_profit_price = entry_price * 1.005  # 0.5% 상승
        
        print(f"진입가: {entry_price} USDT")
        print(f"손절가: {stop_loss_price} USDT")
        print(f"익절가: {take_profit_price} USDT")
        
        # Stop Loss 주문 (가격이 손절가 이하로 내려가면 시장가 매도)
        stop_loss_order = exchange.create_order(
            symbol=symbol,
            type='STOP_MARKET',
            side='sell',
            amount=quantity,
            params={
                'stopPrice': stop_loss_price,
                'reduceOnly': True
            }
        )
        print(f"손절 주문 완료: {stop_loss_order['id']}")
        
        # Take Profit 주문 (가격이 익절가 이상으로 올라가면 시장가 매도)
        take_profit_order = exchange.create_order(
            symbol=symbol,
            type='TAKE_PROFIT_MARKET',
            side='sell',
            amount=quantity,
            params={
                'stopPrice': take_profit_price,
                'reduceOnly': True
            }
        )
        print(f"익절 주문 완료: {take_profit_order['id']}")
        
    elif action == "short":
        print("\n숏(매도) 포지션 진입 중...")
        order = exchange.create_market_sell_order(symbol, quantity)
        print(f"주문 완료: {order}")
        
        # 진입가: 현재가
        entry_price = current_price
        
        # 손절은 진입가의 0.5% 상승, 익절은 0.5% 하락
        stop_loss_price = entry_price * 1.005  # 0.5% 상승
        take_profit_price = entry_price * 0.995  # 0.5% 하락
        
        print(f"진입가: {entry_price} USDT")
        print(f"손절가: {stop_loss_price} USDT")
        print(f"익절가: {take_profit_price} USDT")
        
        # Stop Loss 주문 (가격이 손절가 이상으로 올라가면 시장가 매수)
        stop_loss_order = exchange.create_order(
            symbol=symbol,
            type='STOP_MARKET',
            side='buy',
            amount=quantity,
            params={
                'stopPrice': stop_loss_price,
                'reduceOnly': True
            }
        )
        print(f"손절 주문 완료: {stop_loss_order['id']}")
        
        # Take Profit 주문 (가격이 익절가 이하로 내려가면 시장가 매수)
        take_profit_order = exchange.create_order(
            symbol=symbol,
            type='TAKE_PROFIT_MARKET',
            side='buy',
            amount=quantity,
            params={
                'stopPrice': take_profit_price,
                'reduceOnly': True
            }
        )
        print(f"익절 주문 완료: {take_profit_order['id']}")
        
    else:
        print(f"\n알 수 없는 액션: {action}")

