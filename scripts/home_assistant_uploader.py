#!/usr/bin/env python3
"""
Home Assistant Live Dashboard Uploader for SD PRO Display
Queries https://home.mdrealofficial.com/api/states for Home Assistant metrics,
phone battery status, server CPU speed, and sun cycle!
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

# Home Assistant Credentials
HA_URL = "https://home.mdrealofficial.com"
HA_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiI5MWYzZDNjZDdjNTY0MGE3YTM2NWQ4ZWZhM2QwMDEyYiIsImlhdCI6MTc4NTQzNjI1NSwiZXhwIjoyMTAwNzk2MjU1fQ.TtE4MK6Q9V3TI0EMJNsuDMB2vm3gXW_cwvhXlMuNnw4"

def get_ha_all_states():
    try:
        url = f"{HA_URL}/api/states"
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {HA_TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        })
        with urllib.request.urlopen(req, timeout=6) as resp:
            states = json.loads(resp.read().decode())
            states_dict = {s['entity_id']: s for s in states}
            return states_dict
    except Exception as e:
        print("HA API Error:", e)
        return {}

def generate_240x240_ha_image(states):
    img = Image.new("RGB", (240, 240), color=(10, 14, 24))
    draw = ImageDraw.Draw(img)

    # 1. Header Bar
    draw.rectangle([(0, 0), (240, 28)], fill=(24, 38, 60))
    draw.text((12, 6), "HOME ASSISTANT", fill=(0, 255, 255))
    time_str = time.strftime("%H:%M")
    draw.text((190, 6), time_str, fill=(255, 255, 255))

    # 2. HA Server Status (Top Box: H=60)
    draw.rectangle([(8, 32), (232, 92)], fill=(16, 24, 38), outline=(0, 200, 255), width=2)
    draw.text((14, 36), "HA SERVER & CPU", fill=(0, 200, 255))

    cpu_speed = states.get("sensor.cpu_speed", {}).get("state", "3.55 GHz")
    backup_state = states.get("sensor.backup_backup_manager_state", {}).get("state", "idle").upper()

    draw.text((14, 56), "CPU SPEED:", fill=(200, 220, 255))
    draw.text((115, 56), f"{cpu_speed}", fill=(0, 255, 120))

    draw.text((14, 73), "BACKUP:", fill=(200, 220, 255))
    draw.text((115, 73), f"{backup_state}", fill=(0, 220, 255))

    # 3. Mobile Device (Middle Box: H=60)
    draw.rectangle([(8, 98), (232, 158)], fill=(16, 24, 38), outline=(255, 0, 180), width=2)
    draw.text((14, 102), "PHONE (SC-51C)", fill=(255, 0, 180))

    batt_lvl = states.get("sensor.sc_51c_battery_level", {}).get("state", "26")
    batt_state = states.get("sensor.sc_51c_battery_state", {}).get("state", "discharging").capitalize()

    draw.text((14, 122), "BATTERY:", fill=(200, 220, 255))
    batt_val = int(float(batt_lvl)) if batt_lvl.replace('.','',1).isdigit() else 26
    batt_col = (0, 255, 120) if batt_val > 50 else (255, 200, 0) if batt_val > 20 else (255, 60, 60)
    draw.text((115, 122), f"{batt_val}%", fill=batt_col)

    draw.text((14, 139), "STATUS:", fill=(200, 220, 255))
    draw.text((115, 139), f"{batt_state}", fill=(200, 220, 255))

    # 4. Sun & Environment (Bottom Box: H=56)
    draw.rectangle([(8, 164), (232, 218)], fill=(16, 24, 38), outline=(255, 200, 0), width=2)
    draw.text((14, 168), "SUN CYCLE", fill=(255, 200, 0))

    sun_state = states.get("sun.sun", {}).get("state", "below_horizon").replace("_", " ").title()
    draw.text((14, 188), "SUN:", fill=(200, 220, 255))
    draw.text((70, 188), f"{sun_state}", fill=(255, 200, 0))

    # 5. Footer Status
    draw.text((10, 223), "CONNECTED TO HA", fill=(100, 130, 160))
    draw.text((165, 223), "LIVE", fill=(0, 255, 130))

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
        req2 = urllib.request.Request(f"{TOGGLE_URL}?name=crypto_ticker.jpg&state=0")
        urllib.request.urlopen(req2, timeout=2)
        req3 = urllib.request.Request(f"{CONFIG_URL}?key=theme&value=2")
        urllib.request.urlopen(req3, timeout=2)
    except Exception:
        pass

def main():
    print(f"🚀 Home Assistant Live Dashboard Uploader")
    print(f"Target Device IP: {DEVICE_IP}")
    print(f"HA Server URL: {HA_URL}")
    
    activate_photo_mode()

    while True:
        try:
            states = get_ha_all_states()
            img_bytes = generate_240x240_ha_image(states)
            
            if upload_photo_to_device(img_bytes):
                cpu = states.get("sensor.cpu_speed", {}).get("state", "N/A")
                batt = states.get("sensor.sc_51c_battery_level", {}).get("state", "N/A")
                print(f"[{time.strftime('%H:%M:%S')}] Updated HA Dashboard -> CPU: {cpu} | Phone Battery: {batt}%")
                activate_photo_mode()
            else:
                print(f"[{time.strftime('%H:%M:%S')}] Upload failed")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] Waiting for Home Assistant... ({e})")

        time.sleep(10.0)

if __name__ == "__main__":
    main()
