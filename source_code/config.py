# -*- coding: utf-8 -*-
"""
config.py - Cau hinh he thong IoT mo phong
Hoc phan: Mang cam bien (ELE14102)
"""

# ============================================
# CAU HINH MQTT BROKER
# ============================================
MQTT_CONFIG = {
    'broker_host': 'localhost',      # Dia chi MQTT broker
    'broker_port': 1883,             # Cong mac dinh cua MQTT
    'keepalive': 60,                 # Thoi gian keepalive (giay)
    'topic_prefix': 'sensors',       # Tien to topic
    'qos': 1                         # Muc chat luong dich vu (0, 1, 2)
}

# ============================================
# CAU HINH CO SO DU LIEU
# ============================================
# Lua chon 1: Su dung SQLite (don gian, khong can cai dat them)
DATABASE_CONFIG = {
    'type': 'sqlite',
    'database': 'iot_sensors.db'
}

# Lua chon 2: Su dung MySQL (uncomment neu muon dung MySQL)
# DATABASE_CONFIG = {
#     'type': 'mysql',
#     'host': 'localhost',
#     'port': 3306,
#     'user': 'root',
#     'password': '',
#     'database': 'iot_db'
# }

# ============================================
# CAU HINH SENSOR NODE
# ============================================
SENSOR_CONFIG = {
    # Dai gia tri nhiet do mo phong (°C)
    'temperature': {
        'min': 20.0,
        'max': 40.0,
        'noise': 0.5       # Nhieu ngau nhien
    },
    # Dai gia tri do am mo phong (%)
    'humidity': {
        'min': 40.0,
        'max': 90.0,
        'noise': 2.0
    },
    # Dai gia tri anh sang mo phong (lux)
    'light': {
        'min': 100,
        'max': 1000,
        'noise': 50
    },
    # Chu ky gui du lieu mac dinh (giay)
    'default_interval': 5
}

# ============================================
# CAU HINH WEB DASHBOARD
# ============================================
WEB_CONFIG = {
    'host': '0.0.0.0',
    'port': 5000,
    'debug': True,
    'max_data_points': 50    # So diem du lieu toi da hien thi tren bieu do
}

# ============================================
# CAU HINH CANH BAO
# ============================================
ALERT_THRESHOLDS = {
    'temperature_high': 30.0,    # Canh bao nhiet do cao (°C)
    'temperature_low': 15.0,     # Canh bao nhiet do thap (°C)
    'humidity_high': 85.0,       # Canh bao do am cao (%)
    'humidity_low': 30.0,        # Canh bao do am thap (%)
    'light_low': 200             # Canh bao anh sang yeu (lux)
}

# ============================================
# CAU HINH LOG
# ============================================
LOG_CONFIG = {
    'level': 'INFO',             # DEBUG, INFO, WARNING, ERROR
    'format': '[%(asctime)s] %(levelname)s - %(message)s',
    'date_format': '%Y-%m-%d %H:%M:%S'
}
