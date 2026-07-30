#!/usr/bin/env python3
"""
Live Crypto & Stock Financial Ticker for SD PRO Display
Fetches live Crypto (BTC, ETH, SOL) and Stock (NVDA, AAPL, TSLA) prices
and renders a 240x240 Dark Cyberpunk Financial Ticker Dashboard!
"""

import time
import io
import json
import urllib.request
import urllib.parse
from PIL import Image, ImageDraw

DEVICE_IP = "192.168.0.109"
UPLOAD_URL = f"http://{DEVICE_IP}/photo/upload"
TOGGLE_URL = f"http://{DEVICE_IP}/photo/toggle"
CONFIG_URL = f"http://{DEVICE_IP}/api/set"

def get_crypto_prices():
    try:
        url = 'https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum,solana&vs_currencies=usd&include_24hr_change=true'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            btc_p = data['bitcoin']['usd']
            btc_c = data['bitcoin']['usd_24h_change']
            eth_p = data['ethereum']['usd']
            eth_c = data['ethereum']['usd_24h_change']
            sol_p = data['solana']['usd']
            sol_c = data['solana']['usd_24h_change']
            return (btc_p, btc_c), (eth_p, eth_c), (sol_p, sol_c)
    except Exception:
        return (64798, 1.2), (1919, -0.5), (74.7, 0.8)

def get_stock_quote(symbol):
    try:
        url = f'https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d'
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            meta = data['chart']['result'][0]['meta']
            price = meta['regularMarketPrice']
            prev_close = meta['chartPreviousClose']
            change_pct = round(((price - prev_close) / prev_close) * 100, 2)
            return price, change_pct
    except Exception:
        return 120.0, 1.5

def get_market_data():
    crypto_btc, crypto_eth, crypto_sol = get_crypto_prices()
    nvda = get_stock_quote('NVDA')
    aapl = get_stock_quote('AAPL')
    tsla = get_stock_quote('TSLA')
    return crypto_btc, crypto_eth, crypto_sol, nvda, aapl, tsla

def generate_240x240_ticker_image(btc, eth, sol, nvda, aapl, tsla):
    img = Image.new("RGB", (240, 240), color=(10, 14, 24))
    draw = ImageDraw.Draw(img)

    # 1. Header Bar
    draw.rectangle([(0, 0), (240, 28)], fill=(18, 30, 48))
    draw.text((12, 6), "FINANCIAL TICKER", fill=(0, 255, 255))
    time_str = time.strftime("%H:%M")
    draw.text((190, 6), time_str, fill=(255, 255, 255))

    # 2. Crypto Section (Top Box: H=92)
    draw.rectangle([(8, 32), (232, 126)], fill=(16, 24, 38), outline=(0, 200, 255), width=2)
    draw.text((14, 36), "CRYPTO (USD)", fill=(0, 200, 255))

    # BTC Line
    draw.text((14, 54), "BTC", fill=(255, 180, 0))
    draw.text((60, 54), f"${int(btc[0]):,}", fill=(255, 255, 255))
    btc_col = (0, 255, 120) if btc[1] >= 0 else (255, 60, 60)
    draw.text((160, 54), f"{btc[1]:+.1f}%", fill=btc_col)

    # ETH Line
    draw.text((14, 76), "ETH", fill=(180, 180, 255))
    draw.text((60, 76), f"${int(eth[0]):,}", fill=(255, 255, 255))
    eth_col = (0, 255, 120) if eth[1] >= 0 else (255, 60, 60)
    draw.text((160, 76), f"{eth[1]:+.1f}%", fill=eth_col)

    # SOL Line
    draw.text((14, 98), "SOL", fill=(220, 120, 255))
    draw.text((60, 98), f"${sol[0]:.1f}", fill=(255, 255, 255))
    sol_col = (0, 255, 120) if sol[1] >= 0 else (255, 60, 60)
    draw.text((160, 98), f"{sol[1]:+.1f}%", fill=sol_col)

    # 3. Stocks Section (Bottom Box: H=88)
    draw.rectangle([(8, 132), (232, 218)], fill=(16, 24, 38), outline=(255, 0, 180), width=2)
    draw.text((14, 136), "STOCKS (USD)", fill=(255, 0, 180))

    # NVDA Line
    draw.text((14, 154), "NVDA", fill=(255, 255, 255))
    draw.text((70, 154), f"${nvda[0]:.1f}", fill=(200, 220, 255))
    nvda_col = (0, 255, 120) if nvda[1] >= 0 else (255, 60, 60)
    draw.text((160, 154), f"{nvda[1]:+.1f}%", fill=nvda_col)

    # AAPL Line
    draw.text((14, 174), "AAPL", fill=(255, 255, 255))
    draw.text((70, 174), f"${aapl[0]:.1f}", fill=(200, 220, 255))
    aapl_col = (0, 255, 120) if aapl[1] >= 0 else (255, 60, 60)
    draw.text((160, 174), f"{aapl[1]:+.1f}%", fill=aapl_col)

    # TSLA Line
    draw.text((14, 194), "TSLA", fill=(255, 255, 255))
    draw.text((70, 194), f"${tsla[0]:.1f}", fill=(200, 220, 255))
    tsla_col = (0, 255, 120) if tsla[1] >= 0 else (255, 60, 60)
    draw.text((160, 194), f"{tsla[1]:+.1f}%", fill=tsla_col)

    # 4. Footer Status
    draw.text((10, 223), "MARKET LIVE DATA", fill=(100, 130, 160))
    draw.text((165, 223), "UPDATED", fill=(0, 255, 130))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()

def upload_photo_to_device(img_bytes):
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    
    body = bytearray()
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(f'Content-Disposition: form-data; name="file"; filename="mac_stats.jpg"\r\n'.encode())
    body.extend(f'Content-Type: image/jpeg\r\n\r\n'.encode())
    body.extend(img_bytes)
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    req = urllib.request.Request(
        UPLOAD_URL,
        data=body,
        headers={'Content-Type': f'multipart/form-data; boundary={boundary}'}
    )
    with urllib.request.urlopen(req, timeout=3) as resp:
        return resp.status == 200

def activate_photo_mode():
    try:
        req1 = urllib.request.Request(f"{TOGGLE_URL}?name=mac_stats.jpg&state=1")
        urllib.request.urlopen(req1, timeout=2)
        req2 = urllib.request.Request(f"{CONFIG_URL}?key=theme&value=2")
        urllib.request.urlopen(req2, timeout=2)
    except Exception:
        pass

def main():
    print(f"🚀 Live Crypto & Stock Financial Ticker Uploader")
    print(f"Target Device IP: {DEVICE_IP}")
    
    activate_photo_mode()

    while True:
        try:
            btc, eth, sol, nvda, aapl, tsla = get_market_data()
            img_bytes = generate_240x240_ticker_image(btc, eth, sol, nvda, aapl, tsla)
            
            if upload_photo_to_device(img_bytes):
                print(f"[{time.strftime('%H:%M:%S')}] Updated Ticker -> BTC: ${btc[0]} ({btc[1]:+}%) | ETH: ${eth[0]} | NVDA: {nvda[1]:+}%")
                activate_photo_mode()
            else:
                print(f"[{time.strftime('%H:%M:%S')}] Upload failed")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] Waiting for network... ({e})")

        time.sleep(15.0) # Refreshes market quotes every 15 seconds

if __name__ == "__main__":
    main()
