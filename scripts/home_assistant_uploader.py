#!/usr/bin/env python3
"""
Home Assistant Live Dashboard Uploader for SD PRO Display
Queries Home Assistant REST API for room temperatures, smart light states,
door sensors, or energy usage, and streams a 240x240 dashboard to the display!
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

# ----------------------------------------------------
# HOME ASSISTANT CONFIGURATION
# ----------------------------------------------------
HA_URL = "http://homeassistant.local:8123"  # Or http://192.168.0.XXX:8123
HA_TOKEN = "YOUR_LONG_LIVED_ACCESS_TOKEN_HERE"  # Generated in HA Profile -> Long-Lived Access Tokens

# Sensor entity IDs to display
SENSOR_TEMP = "sensor.living_room_temperature"
SENSOR_HUMIDITY = "sensor.living_room_humidity"
SENSOR_LIGHTS = "group.all_lights"
SENSOR_POWER = "sensor.home_power_consumption"

def get_ha_entity_state(entity_id):
    try:
        url = f"{HA_URL}/api/states/{entity_id}"
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {HA_TOKEN}",
            "Content-Type": "application/json"
        })
        with urllib.request.urlopen(req, timeout=4) as resp:
            data = json.loads(resp.read().decode())
            return data.get('state', 'N/A'), data.get('attributes', {}).get('unit_of_measurement', '')
    except Exception:
        return "N/A", ""

def generate_240x240_ha_image(temp, hum, lights, power):
    img = Image.new("RGB", (240, 240), color=(10, 14, 24))
    draw = ImageDraw.Draw(img)

    # 1. Header Bar
    draw.rectangle([(0, 0), (240, 28)], fill=(18, 32, 52))
    draw.text((12, 6), "HOME ASSISTANT", fill=(0, 255, 255))
    time_str = time.strftime("%H:%M")
    draw.text((190, 6), time_str, fill=(255, 255, 255))

    # 2. Climate Section (Top Box: H=85)
    draw.rectangle([(8, 32), (232, 118)], fill=(16, 24, 38), outline=(0, 200, 255), width=2)
    draw.text((14, 36), "CLIMATE", fill=(0, 200, 255))

    # Temperature
    draw.text((14, 56), "ROOM TEMP:", fill=(200, 220, 255))
    draw.text((120, 56), f"{temp[0]} {temp[1]}", fill=(0, 255, 120))

    # Humidity
    draw.text((14, 82), "HUMIDITY:", fill=(200, 220, 255))
    draw.text((120, 82), f"{hum[0]} {hum[1]}", fill=(0, 220, 255))

    # 3. Smart Home Status (Bottom Box: H=92)
    draw.rectangle([(8, 124), (232, 218)], fill=(16, 24, 38), outline=(255, 160, 0), width=2)
    draw.text((14, 128), "SMART HOME STATUS", fill=(255, 160, 0))

    # Lights
    draw.text((14, 150), "LIGHTS:", fill=(200, 220, 255))
    light_col = (0, 255, 120) if lights[0].lower() in ['on', 'home'] else (180, 180, 180)
    draw.text((120, 150), f"{lights[0].upper()}", fill=light_col)

    # Power Consumption
    draw.text((14, 178), "POWER:", fill=(200, 220, 255))
    draw.text((120, 178), f"{power[0]} {power[1]}", fill=(255, 200, 0))

    # 4. Footer Status
    draw.text((10, 223), "HOME ASSISTANT API", fill=(100, 130, 160))
    draw.text((165, 223), "CONNECTED", fill=(0, 255, 130))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()

def upload_photo_to_device(img_bytes):
    boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
    
    body = bytearray()
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(f'Content-Disposition: form-data; name="file"; filename="ha_dashboard.jpg"\r\n'.encode())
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
        req1 = urllib.request.Request(f"{TOGGLE_URL}?name=ha_dashboard.jpg&state=1")
        urllib.request.urlopen(req1, timeout=2)
        req2 = urllib.request.Request(f"{CONFIG_URL}?key=theme&value=2")
        urllib.request.urlopen(req2, timeout=2)
    except Exception:
        pass

def main():
    print(f"🚀 Home Assistant Live Dashboard Uploader")
    print(f"Target Device IP: {DEVICE_IP}")
    print(f"HA Server URL: {HA_URL}")
    
    activate_photo_mode()

    while True:
        try:
            temp = get_ha_entity_state(SENSOR_TEMP)
            hum = get_ha_entity_state(SENSOR_HUMIDITY)
            lights = get_ha_entity_state(SENSOR_LIGHTS)
            power = get_ha_entity_state(SENSOR_POWER)

            img_bytes = generate_240x240_ha_image(temp, hum, lights, power)
            
            if upload_photo_to_device(img_bytes):
                print(f"[{time.strftime('%H:%M:%S')}] Updated HA Dashboard -> Temp: {temp[0]} | Hum: {hum[0]} | Lights: {lights[0]}")
                activate_photo_mode()
            else:
                print(f"[{time.strftime('%H:%M:%S')}] Upload failed")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] Waiting for Home Assistant... ({e})")

        time.sleep(10.0)

if __name__ == "__main__":
    main()
