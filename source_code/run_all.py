# -*- coding: utf-8 -*-
"""
run_all.py - Khoi dong toan bo he thong IoT mo phong
Hoc phan: Mang cam bien (ELE14102)

Script nay khoi dong dong thoi:
1. Nhieu nut cam bien ao
2. MQTT Gateway
3. Web Dashboard

Su dung:
    python run_all.py
    
Sau do truy cap: http://localhost:5000
"""

import sys
import time
import signal
import threading
import logging
from typing import List

from config import LOG_CONFIG, WEB_CONFIG

# Cau hinh logging
logging.basicConfig(
    level=getattr(logging, LOG_CONFIG['level']),
    format=LOG_CONFIG['format'],
    datefmt=LOG_CONFIG['date_format']
)
logger = logging.getLogger(__name__)

# Danh sach cac thread va process
threads: List[threading.Thread] = []
running = True


def signal_handler(signum, frame):
    """Xu ly tin hieu dung (Ctrl+C)."""
    global running
    print("\n")
    logger.info("Nhan tin hieu dung. Dang tat he thong...")
    running = False


def run_sensor_node(node_id: str, interval: int):
    """
    Chay mot nut cam bien trong thread rieng.
    
    Args:
        node_id: Dinh danh node
        interval: Chu ky gui du lieu
    """
    from sensor_node import VirtualSensorNode
    
    node = VirtualSensorNode(node_id, interval)
    
    if not node.connect():
        logger.error(f"[{node_id}] Khong the ket noi MQTT")
        return
    
    node.is_running = True
    
    while running and node.is_running:
        try:
            data = node.collect_data()
            node.publish_data(data)
            time.sleep(interval)
        except Exception as e:
            logger.error(f"[{node_id}] Loi: {e}")
            break
    
    node.stop()


def run_gateway():
    """Chay MQTT Gateway trong thread rieng."""
    from mqtt_gateway import MQTTGateway
    
    gateway = MQTTGateway()
    
    if not gateway.connect():
        logger.error("[Gateway] Khong the ket noi MQTT")
        return
    
    gateway.mqtt_client.loop_start()
    
    while running:
        time.sleep(1)
    
    gateway.stop()


def run_web_server():
    """Chay Flask web server."""
    from web_dashboard import app
    
    # Tat logging verbose cua Flask/Werkzeug
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.WARNING)
    
    try:
        app.run(
            host=WEB_CONFIG['host'],
            port=WEB_CONFIG['port'],
            debug=False,
            use_reloader=False,
            threaded=True
        )
    except Exception as e:
        if running:
            logger.error(f"[WebServer] Loi: {e}")


def check_mosquitto():
    """Kiem tra MQTT broker co dang chay khong."""
    import socket
    
    from config import MQTT_CONFIG
    
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(2)
    
    try:
        result = sock.connect_ex((MQTT_CONFIG['broker_host'], MQTT_CONFIG['broker_port']))
        sock.close()
        return result == 0
    except:
        return False


def main():
    """Ham chinh - khoi dong toan bo he thong."""
    global threads, running
    
    print("=" * 70)
    print("   HE THONG IoT MO PHONG - MANG CAM BIEN (ELE14102)")
    print("   Hoc vien Cong nghe Buu chinh Vien thong (PTIT)")
    print("=" * 70)
    print()
    
    # Kiem tra MQTT broker
    print("[Kiem tra] Dang kiem tra MQTT broker (Mosquitto)...")
    if not check_mosquitto():
        print()
        print("=" * 70)
        print("   LOI: MQTT Broker (Mosquitto) khong chay!")
        print("=" * 70)
        print()
        print("Vui long khoi dong Mosquitto truoc khi chay chuong trinh:")
        print()
        print("  Windows:")
        print("    - Mo Services (services.msc)")
        print("    - Tim va Start 'Mosquitto Broker'")
        print()
        print("  Linux:")
        print("    $ sudo systemctl start mosquitto")
        print()
        print("  macOS:")
        print("    $ brew services start mosquitto")
        print()
        print("=" * 70)
        sys.exit(1)
    
    print("[Kiem tra] MQTT broker OK!")
    print()
    
    # Dang ky xu ly tin hieu
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Cau hinh cac nut cam bien
    sensor_configs = [
        {'node_id': 'sensor_01', 'interval': 3},
        {'node_id': 'sensor_02', 'interval': 5},
        {'node_id': 'sensor_03', 'interval': 7},
    ]
    
    print("Dang khoi dong he thong...")
    print()
    
    # Khoi dong Gateway
    print("[1/5] Khoi dong MQTT Gateway...")
    gateway_thread = threading.Thread(target=run_gateway, daemon=True)
    gateway_thread.start()
    threads.append(gateway_thread)
    time.sleep(1)
    
    # Khoi dong cac sensor nodes
    for i, config in enumerate(sensor_configs, start=2):
        print(f"[{i}/5] Khoi dong {config['node_id']} (interval={config['interval']}s)...")
        sensor_thread = threading.Thread(
            target=run_sensor_node,
            args=(config['node_id'], config['interval']),
            daemon=True
        )
        sensor_thread.start()
        threads.append(sensor_thread)
        time.sleep(0.5)
    
    # Khoi dong Web Server
    print(f"[5/5] Khoi dong Web Dashboard (port {WEB_CONFIG['port']})...")
    web_thread = threading.Thread(target=run_web_server, daemon=True)
    web_thread.start()
    threads.append(web_thread)
    time.sleep(2)
    
    print()
    print("=" * 70)
    print("   HE THONG DA SAN SANG!")
    print("=" * 70)
    print()
    print(f"   Web Dashboard: http://localhost:{WEB_CONFIG['port']}")
    print()
    print("   Cac thanh phan dang chay:")
    print("   - MQTT Gateway: lang nghe topic 'sensors/#'")
    for config in sensor_configs:
        print(f"   - {config['node_id']}: gui du lieu moi {config['interval']}s")
    print()
    print("   Nhan Ctrl+C de dung he thong")
    print("=" * 70)
    print()
    
    # Vong lap chinh - giu chuong trinh chay
    try:
        while running:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    
    print()
    logger.info("Dang dong cac ket noi...")
    running = False
    time.sleep(2)
    
    print()
    print("=" * 70)
    print("   HE THONG DA DUNG")
    print("=" * 70)


if __name__ == "__main__":
    main()
