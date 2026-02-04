# -*- coding: utf-8 -*-
"""
mqtt_gateway.py - MQTT Gateway nhan du lieu tu cac nut cam bien
Hoc phan: Mang cam bien (ELE14102)

Module nay dong vai tro cong ket noi (Gateway) trong kien truc IoT:
- Nhan du lieu tu cac nut cam bien qua MQTT
- Parse va xac thuc du lieu
- Luu tru vao co so du lieu
- Kiem tra nguong va tao canh bao

Lien quan den noi dung Chuong 5: Ung dung trong IoT
- Tich hop mang cam bien vao he thong IoT
- Xay dung he thong hoan chinh

Su dung:
    python mqtt_gateway.py
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional

import paho.mqtt.client as mqtt

from config import MQTT_CONFIG, ALERT_THRESHOLDS, LOG_CONFIG
from database_handler import DatabaseHandler

# Cau hinh logging
logging.basicConfig(
    level=getattr(logging, LOG_CONFIG['level']),
    format=LOG_CONFIG['format'],
    datefmt=LOG_CONFIG['date_format']
)
logger = logging.getLogger(__name__)


class MQTTGateway:
    """
    MQTT Gateway - Cong ket noi nhan du lieu tu mang cam bien.
    
    Gateway thuc hien cac chuc nang:
    1. Subscribe cac topic tu nut cam bien
    2. Nhan va parse du lieu JSON
    3. Luu tru vao co so du lieu
    4. Kiem tra nguong canh bao
    
    Trong kien truc IoT 3 tang:
    - Tang 1: Nut cam bien (sensor nodes)
    - Tang 2: Gateway (module nay)
    - Tang 3: Cloud/Server (web dashboard)
    
    Attributes:
        db: Doi tuong xu ly co so du lieu
        mqtt_client: Client MQTT
        is_running: Trang thai hoat dong
    """
    
    def __init__(self):
        """Khoi tao MQTT Gateway."""
        # Khoi tao ket noi database
        self.db = DatabaseHandler()
        
        # Khoi tao MQTT client
        self.mqtt_client = mqtt.Client(client_id="iot_gateway")
        self.mqtt_client.on_connect = self._on_connect
        self.mqtt_client.on_message = self._on_message
        self.mqtt_client.on_disconnect = self._on_disconnect
        
        self.is_running = False
        self._message_count = 0
        
        logger.info("[Gateway] Khoi tao MQTT Gateway")
    
    def _on_connect(self, client, userdata, flags, rc):
        """
        Callback khi ket noi thanh cong den MQTT broker.
        
        Sau khi ket noi, Gateway se subscribe cac topic:
        - sensors/# : Nhan du lieu tu tat ca sensor nodes
        - commands/gateway : Nhan lenh dieu khien (mo rong)
        """
        if rc == 0:
            logger.info("[Gateway] Da ket noi den MQTT broker")
            
            # Subscribe topic nhan du lieu tu sensors
            topic = f"{MQTT_CONFIG['topic_prefix']}/#"
            self.mqtt_client.subscribe(topic, qos=MQTT_CONFIG['qos'])
            logger.info(f"[Gateway] Subscribe topic: {topic}")
        else:
            error_messages = {
                1: "Phien ban giao thuc khong dung",
                2: "Client ID khong hop le",
                3: "Server khong kha dung",
                4: "Username/password sai",
                5: "Khong duoc phep ket noi"
            }
            msg = error_messages.get(rc, f"Loi khong xac dinh ({rc})")
            logger.error(f"[Gateway] Ket noi that bai: {msg}")
    
    def _on_disconnect(self, client, userdata, rc):
        """Callback khi mat ket noi."""
        if rc != 0:
            logger.warning(f"[Gateway] Mat ket noi bat thuong, ma: {rc}")
        else:
            logger.info("[Gateway] Da ngat ket noi")
    
    def _on_message(self, client, userdata, msg):
        """
        Callback xu ly tin nhan nhan duoc.
        
        Quy trinh xu ly:
        1. Parse JSON payload
        2. Trich xuat du lieu cam bien
        3. Kiem tra nguong canh bao
        4. Luu vao co so du lieu
        
        Args:
            client: MQTT client
            userdata: Du lieu nguoi dung (khong su dung)
            msg: Tin nhan MQTT nhan duoc
        """
        self._message_count += 1
        
        try:
            # Parse JSON payload
            payload = msg.payload.decode('utf-8')
            data = json.loads(payload)
            
            logger.debug(f"[Gateway] Nhan tu {msg.topic}: {payload}")
            
            # Trich xuat thong tin
            node_id = data.get('node_id', 'unknown')
            timestamp_str = data.get('timestamp')
            sensors = data.get('sensors', {})
            
            # Parse timestamp
            timestamp = None
            if timestamp_str:
                try:
                    timestamp = datetime.fromisoformat(timestamp_str)
                except ValueError:
                    timestamp = datetime.now()
            else:
                timestamp = datetime.now()
            
            # Lay gia tri cam bien
            temperature = sensors.get('temperature', 0)
            humidity = sensors.get('humidity', 0)
            light = sensors.get('light', 0)
            
            # Kiem tra nguong canh bao
            self._check_alerts(node_id, temperature, humidity, light)
            
            # Luu vao database
            self.db.insert_sensor_data(
                node_id=node_id,
                temperature=temperature,
                humidity=humidity,
                light=light,
                timestamp=timestamp
            )
            
            logger.info(
                f"[Gateway] Luu du lieu: {node_id} - "
                f"T:{temperature}°C, H:{humidity}%, L:{light}lux"
            )
            
        except json.JSONDecodeError as e:
            logger.error(f"[Gateway] Loi parse JSON: {e}")
        except Exception as e:
            logger.error(f"[Gateway] Loi xu ly tin nhan: {e}")
    
    def _check_alerts(self, node_id: str, temp: float, humi: float, light: int):
        """
        Kiem tra nguong canh bao cho du lieu cam bien.
        
        Cac nguong canh bao duoc dinh nghia trong config.py.
        Khi vuot nguong, canh bao se duoc:
        1. Ghi log
        2. Luu vao database
        3. (Mo rong) Gui thong bao
        
        Args:
            node_id: Dinh danh nut cam bien
            temp: Nhiet do
            humi: Do am
            light: Cuong do anh sang
        """
        alerts = []
        
        # Kiem tra nhiet do cao
        if temp > ALERT_THRESHOLDS['temperature_high']:
            alerts.append(('temperature_high', temp, ALERT_THRESHOLDS['temperature_high']))
        
        # Kiem tra nhiet do thap
        if temp < ALERT_THRESHOLDS['temperature_low']:
            alerts.append(('temperature_low', temp, ALERT_THRESHOLDS['temperature_low']))
        
        # Kiem tra do am cao
        if humi > ALERT_THRESHOLDS['humidity_high']:
            alerts.append(('humidity_high', humi, ALERT_THRESHOLDS['humidity_high']))
        
        # Kiem tra do am thap
        if humi < ALERT_THRESHOLDS['humidity_low']:
            alerts.append(('humidity_low', humi, ALERT_THRESHOLDS['humidity_low']))
        
        # Kiem tra anh sang yeu
        if light < ALERT_THRESHOLDS['light_low']:
            alerts.append(('light_low', light, ALERT_THRESHOLDS['light_low']))
        
        # Luu cac canh bao
        for alert_type, value, threshold in alerts:
            self.db.insert_alert(node_id, alert_type, value, threshold)
            logger.warning(
                f"[CANH BAO] {node_id}: {alert_type} - "
                f"Gia tri: {value}, Nguong: {threshold}"
            )
    
    def connect(self) -> bool:
        """
        Ket noi den MQTT broker.
        
        Returns:
            bool: True neu ket noi thanh cong
        """
        try:
            self.mqtt_client.connect(
                MQTT_CONFIG['broker_host'],
                MQTT_CONFIG['broker_port'],
                MQTT_CONFIG['keepalive']
            )
            return True
        except Exception as e:
            logger.error(f"[Gateway] Loi ket noi broker: {e}")
            return False
    
    def run(self):
        """
        Vong lap chinh cua Gateway.
        
        Gateway se:
        1. Ket noi den MQTT broker
        2. Bat dau vong lap lang nghe tin nhan
        3. Xu ly tin nhan khi nhan duoc
        """
        if not self.connect():
            logger.error("[Gateway] Khong the khoi dong do loi ket noi")
            return
        
        self.is_running = True
        logger.info("[Gateway] Bat dau lang nghe du lieu tu sensors...")
        
        try:
            # Vong lap chinh - xu ly tin nhan MQTT
            self.mqtt_client.loop_forever()
            
        except KeyboardInterrupt:
            logger.info("[Gateway] Nhan tin hieu dung")
        finally:
            self.stop()
    
    def run_in_background(self):
        """
        Chay Gateway trong background (khong block).
        
        Phu hop khi can chay cung voi web server.
        """
        if not self.connect():
            logger.error("[Gateway] Khong the khoi dong")
            return
        
        self.mqtt_client.loop_start()
        self.is_running = True
        logger.info("[Gateway] Chay trong background")
    
    def stop(self):
        """Dung Gateway va dong ket noi."""
        self.is_running = False
        self.mqtt_client.loop_stop()
        self.mqtt_client.disconnect()
        self.db.close()
        logger.info(f"[Gateway] Da dung. Tong so tin nhan da xu ly: {self._message_count}")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Lay thong ke hoat dong cua Gateway.
        
        Returns:
            Dict chua thong tin thong ke
        """
        return {
            'is_running': self.is_running,
            'message_count': self._message_count,
            'broker': f"{MQTT_CONFIG['broker_host']}:{MQTT_CONFIG['broker_port']}"
        }


def main():
    """Ham chinh - khoi dong MQTT Gateway."""
    print("=" * 60)
    print("MQTT GATEWAY - CONG KET NOI HE THONG IoT")
    print("Hoc phan: Mang cam bien (ELE14102)")
    print("=" * 60)
    print(f"MQTT Broker: {MQTT_CONFIG['broker_host']}:{MQTT_CONFIG['broker_port']}")
    print(f"Topic: {MQTT_CONFIG['topic_prefix']}/#")
    print("=" * 60)
    print("Nhan Ctrl+C de dung...")
    print()
    
    gateway = MQTTGateway()
    gateway.run()


if __name__ == "__main__":
    main()
