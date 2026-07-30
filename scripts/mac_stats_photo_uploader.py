#!/usr/bin/env python3
"""
Ultimate Mac Hardware & System Monitor with Live Sparkline Trend Graphs
Features:
- CPU Load % & Top Active Process Name
- Live CPU 15-Sample Rolling Sparkline Graph
- RAM Usage % (GB metrics) & RAM Rolling Sparkline Graph
- Network Bandwidth (Live Download & Upload Speed)
- SSD Storage Space & Mac Uptime
- Battery / AC Power Status
"""

import time
import io
import subprocess
import urllib.request
import urllib.parse
from PIL import Image, ImageDraw

DEVICE_IP = "192.168.0.109"
UPLOAD_URL = f"http://{DEVICE_IP}/photo/upload"
TOGGLE_URL = f"http://{DEVICE_IP}/photo/toggle"
CONFIG_URL = f"http://{DEVICE_IP}/api/set"

prev_net_bytes = (0, 0, time.time())
cpu_history = [10.0] * 15
ram_history = [40.0] * 15

def get_mac_stats():
    global prev_net_bytes

    # 1. Read CPU % & Top Process Name
    try:
        cpu_raw = subprocess.check_output("ps -A -o %cpu | awk '{s+=$1} END {print s}'", shell=True).decode().strip()
        cores = int(subprocess.check_output("sysctl -n hw.logicalcpu", shell=True).decode().strip() or "8")
        cpu_pct = min(99.0, max(0.0, round(float(cpu_raw) / cores, 1))) if cpu_raw else 0.0
    except Exception:
        cpu_pct = 15.0

    try:
        top_proc = subprocess.check_output("ps -c -Ao pcpu,comm -r | head -n 2 | tail -n 1", shell=True).decode().strip().split()
        top_name = top_proc[1][:10] if len(top_proc) > 1 else 'System'
    except Exception:
        top_name = 'System'

    # 2. Read RAM %
    try:
        total_b = int(subprocess.check_output("sysctl -n hw.memsize", shell=True).decode().strip())
        vm_stat = subprocess.check_output("vm_stat", shell=True).decode()
        page_size = 4096
        p_active = p_wired = 0
        for line in vm_stat.splitlines():
            if "page size of" in line: page_size = int(line.split()[7])
            elif "Pages active:" in line: p_active = int(line.split(":")[1].strip().rstrip('.'))
            elif "Pages wired down:" in line: p_wired = int(line.split(":")[1].strip().rstrip('.'))
        used_b = (p_active + p_wired) * page_size
        ram_used_gb = round(used_b / (1024**3), 1)
        ram_total_gb = round(total_b / (1024**3), 1)
        ram_pct = min(99.0, max(0.0, round((used_b / total_b) * 100, 1)))
    except Exception:
        ram_used_gb = 8.2
        ram_total_gb = 16.0
        ram_pct = 51.0

    # 3. Read Network Bandwidth
    try:
        out = subprocess.check_output("netstat -ib", shell=True).decode()
        ibytes = obytes = 0
        for line in out.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 10 and not parts[0].startswith('lo'):
                try:
                    ibytes += int(parts[6])
                    obytes += int(parts[9])
                except ValueError:
                    pass
        
        now = time.time()
        p_in, p_out, p_time = prev_net_bytes
        dt = max(0.5, now - p_time)
        
        down_speed_kbs = max(0.0, (ibytes - p_in) / 1024.0 / dt) if p_in > 0 else 0.0
        up_speed_kbs = max(0.0, (obytes - p_out) / 1024.0 / dt) if p_out > 0 else 0.0
        
        prev_net_bytes = (ibytes, obytes, now)
    except Exception:
        down_speed_kbs = 120.0
        up_speed_kbs = 45.0

    # 4. Read Disk & Battery & Uptime
    try:
        df_out = subprocess.check_output("df -h / | tail -n 1", shell=True).decode().split()
        disk_avail = df_out[3]
    except Exception:
        disk_avail = "1.5T"

    try:
        batt_out = subprocess.check_output("pmset -g batt", shell=True).decode()
        batt_line = [l for l in batt_out.splitlines() if 'InternalBattery' in l or '%' in l]
        batt_pct = batt_line[0].split('\t')[1].split(';')[0] if batt_line else '100%'
    except Exception:
        batt_pct = '100%'

    try:
        uptime_out = subprocess.check_output("uptime", shell=True).decode().strip()
        uptime_str = uptime_out.split("up ")[1].split(",")[0].strip() if "up " in uptime_out else "0m"
    except Exception:
        uptime_str = "1h"

    return cpu_pct, top_name, ram_pct, ram_used_gb, ram_total_gb, down_speed_kbs, up_speed_kbs, disk_avail, batt_pct, uptime_str

def format_speed(kbs):
    if kbs >= 1024.0:
        return f"{kbs / 1024.0:.1f} M/s"
    return f"{int(kbs)} K/s"

def generate_240x240_image(cpu, top_name, ram, ram_used, ram_total, down_kbs, up_kbs, disk_avail, batt_pct, uptime_str):
    global cpu_history, ram_history
    
    # Update rolling history
    cpu_history.pop(0)
    cpu_history.append(cpu)
    ram_history.pop(0)
    ram_history.append(ram)

    img = Image.new("RGB", (240, 240), color=(10, 14, 24))
    draw = ImageDraw.Draw(img)

    # 1. Header Bar (H=26)
    draw.rectangle([(0, 0), (240, 26)], fill=(20, 32, 52))
    draw.text((12, 5), "MAC M4 MON", fill=(0, 255, 255))
    draw.text((120, 5), f"UP:{uptime_str}", fill=(180, 200, 230))
    draw.text((195, 5), f"{batt_pct}", fill=(0, 255, 120))

    # 2. CPU Card (Top Box: H=52)
    draw.rectangle([(8, 30), (232, 82)], fill=(18, 26, 40), outline=(0, 160, 255), width=2)
    draw.text((14, 34), "CPU", fill=(200, 220, 255))
    draw.text((50, 34), f"Top:{top_name}", fill=(140, 170, 210))
    
    cpu_color = (0, 255, 130) if cpu < 60 else (255, 200, 0) if cpu < 85 else (255, 60, 60)
    draw.text((170, 34), f"{int(cpu)}%", fill=cpu_color)

    # CPU Sparkline Graph
    points = []
    for i, val in enumerate(cpu_history):
        x = 16 + int(i * (208 / 14))
        y = 74 - int(map_range(val, 0, 100, 0, 20))
        points.append((x, y))
    if len(points) > 1:
        draw.line(points, fill=cpu_color, width=2)

    # 3. RAM Card (Middle Box: H=52)
    draw.rectangle([(8, 88), (232, 140)], fill=(18, 26, 40), outline=(255, 0, 200), width=2)
    draw.text((14, 92), "RAM", fill=(200, 220, 255))
    draw.text((55, 92), f"{ram_used:.1f}/{ram_total:.1f}GB", fill=(140, 170, 210))
    
    ram_color = (0, 220, 255) if ram < 70 else (255, 160, 0) if ram < 90 else (255, 50, 50)
    draw.text((170, 92), f"{int(ram)}%", fill=ram_color)

    # RAM Sparkline Graph
    ram_points = []
    for i, val in enumerate(ram_history):
        x = 16 + int(i * (208 / 14))
        y = 132 - int(map_range(val, 0, 100, 0, 20))
        ram_points.append((x, y))
    if len(ram_points) > 1:
        draw.line(ram_points, fill=ram_color, width=2)

    # 4. Network & Disk Grid (Bottom Box: H=68)
    draw.rectangle([(8, 146), (232, 214)], fill=(18, 26, 40), outline=(0, 255, 180), width=2)
    
    # DL & UL Speeds
    draw.text((14, 152), "DL:", fill=(0, 255, 180))
    draw.text((42, 152), format_speed(down_kbs), fill=(255, 255, 255))
    
    draw.text((125, 152), "UL:", fill=(255, 180, 0))
    draw.text((155, 152), format_speed(up_kbs), fill=(255, 255, 255))

    # SSD Disk Free & LAN status
    draw.text((14, 182), "SSD FREE:", fill=(200, 220, 255))
    draw.text((100, 182), f"{disk_avail}", fill=(0, 220, 255))

    # 5. Footer Time
    time_str = time.strftime("%H:%M:%S")
    draw.text((10, 222), f"LIVE MONITOR", fill=(100, 120, 150))
    draw.text((160, 222), time_str, fill=(0, 255, 130))

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()

def map_range(x, in_min, in_max, out_min, out_max):
    return (x - in_min) * (out_max - out_min) / (in_max - in_min)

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
    print(f"🚀 Ultimate Sparkline Mac Hardware & System Monitor")
    print(f"Target Device IP: {DEVICE_IP}")
    
    activate_photo_mode()

    # Initial net bytes sample
    get_mac_stats()
    time.sleep(1.0)

    while True:
        try:
            cpu, top_name, ram, ram_used, ram_total, down_kbs, up_kbs, disk_avail, batt_pct, uptime_str = get_mac_stats()
            img_bytes = generate_240x240_image(cpu, top_name, ram, ram_used, ram_total, down_kbs, up_kbs, disk_avail, batt_pct, uptime_str)
            
            if upload_photo_to_device(img_bytes):
                print(f"[{time.strftime('%H:%M:%S')}] Updated -> CPU:{cpu}% ({top_name}) | RAM:{ram}% | DL:{format_speed(down_kbs)} | UL:{format_speed(up_kbs)} | UP:{uptime_str}")
                activate_photo_mode()
            else:
                print(f"[{time.strftime('%H:%M:%S')}] Upload failed")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] Waiting for connection... ({e})")

        time.sleep(2.5)

if __name__ == "__main__":
    main()
