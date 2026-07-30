# 📺 ESP8266 SD PRO & GeekMagic Weather Display Project

Firmware binaries, custom PlatformIO C++ source code, and live Python display auto-uploaders for **JUZIPi SD PRO** and **GeekMagic SmallTV Ultra** ESP8266 weather clock displays.

---

## 📁 Repository Structure

```text
.
├── bin_sdpro/
│   └── SDPro_V1.0.6_20260525_174828.bin    # Factory Official Firmware V1.0.6 for JUZIPi SD PRO
├── bin_geekmagic/
│   └── FW-Smalltv-Ultra-V9.0.50.bin        # Factory Official Firmware V9.0.50 for GeekMagic SmallTV Ultra
├── scripts/
│   ├── mac_stats_photo_uploader.py        # Live Mac CPU, RAM, Network Bandwidth & Sparkline Monitor
│   └── crypto_stock_ticker_uploader.py     # Live Crypto (BTC/ETH/SOL) & Stock (NVDA/AAPL/TSLA) Ticker
└── src/
    ├── main.cpp                             # Custom ESP8266 C++ source code
    └── platformio.ini                        # PlatformIO build configuration
```

---

## ⚡ Firmware Binaries

### 1. `bin_sdpro/`
Contains `SDPro_V1.0.6_20260525_174828.bin`. 
* **Target Board**: ESP8266 (ESP-12F / ESP-12E)
* **Web OTA Rule**: Filenames uploaded via the Web OTA interface MUST start with `SDP` (e.g. `SDPro_V1.0.6_20260525_174828.bin`).

### 2. `bin_geekmagic/`
Contains `FW-Smalltv-Ultra-V9.0.50.bin`.
* **Target Board**: ESP8266 (GeekMagic SmallTV Ultra)

---

## 🚀 Live Python Uploaders (`/photo/upload`)

These Python scripts generate 240×240 high-resolution dark mode graphics and stream them wirelessly to the device's Photo Manager API endpoint (`POST /photo/upload`).

### 1. Mac Hardware & Bandwidth Monitor
```bash
python3 scripts/mac_stats_photo_uploader.py
```
* **Features**: Live CPU Load %, RAM GB usage, rolling vector sparkline trend charts, network Download/Upload speeds, SSD space, and Battery status.

### 2. Live Crypto & Stock Market Ticker
```bash
python3 scripts/crypto_stock_ticker_uploader.py
```
* **Features**: Live Bitcoin (BTC), Ethereum (ETH), Solana (SOL) prices from CoinGecko API + NVIDIA (NVDA), Apple (AAPL), and Tesla (TSLA) stock quotes with 24h % change indicators.

---

## 🛠️ Requirements & Installation
* Python 3.x
* `Pillow` (PIL) library:
  ```bash
  pip install pillow
  ```
