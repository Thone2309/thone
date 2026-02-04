# -*- coding: utf-8 -*-
"""
sensor_node.py - Mo phong nut cam bien ao (Virtual Sensor Node)
Hoc phan: Mang cam bien (ELE14102)

Module nay mo phong hoat dong cua mot nut cam bien trong mang WSN:
- Thu thap du lieu tu cac cam bien (mo phong bang so ngau nhien)
- Dong goi du lieu theo dinh dang JSON
- Gui du lieu len MQTT broker theo co che publish/subscribe

Lien quan den noi dung Chuong 4: Kien truc nut don va phan mem
- Phan cung: Vi dieu khien + cam bien
- Phan mem: Thu thap du lieu + truyen thong

Su dung:
    python sensor_node.py --node-id sensor_01 --interval 5
"""

import json
import time
import random
import argparse
import logging
from datetime import datetime
from typing import Dict, Any

import paho.mqtt.client as mqtt

from config import MQTT_CONFIG, SENSOR_CONFIG, LOG_CONFIG

# Cau hinh logging
logging.basicConfig(
    level=getattr(logging, LOG_CONFIG['level']),
    format=LOG_CONFIG['format'],
    datefmt=LOG_CONFIG['date_format']
)
logger = logging.getLogger(__name__)


class VirtualSensorNode:
    """
    Lop mo phong nut cam bien ao.
    
    Nut cam bien nay mo phong cac thanh phan:
    1. Cam bien nhiet do (DHT11/DHT22)
    2. Cam bien do am (DHT11/DHT22)
    3. Cam bien anh sang (Quang tro/LDR)
    
    Du lieu duoc sinh ngau nhien trong pham vi thuc te,
    co them nhieu Gaussian de mo phong sai so do luong.
    
    Attributes:
        node_id (str): Dinh danh duy nhat cua nut cam bien
        mqtt_client: Client MQTT de gui du lieu
        interval (int): Chu ky gui du lieu (giay)
        is_running (bool): Trang thai hoat dong
    """
    
    def __init__(self, node_id: str, interval: int = 5):
        """
        Khoi tao nut cam bien ao.
        
        Args:
            node_id: Dinh danh duy nhat cua nut
            interval: Chu ky gui du lieu (giay)
        """
        self.node_id = node_id
        self.interval = interval
        self.is_running = False
        
        # Gia tri hien tai (de mo phong su thay doi tu tu)
        self._current_temp = random.uniform(
            SENSOR_CONFIG['temperature']['min'],
            SENSOR_CONFIG['temperature']['max']
        )
        self._current_humidity = random.uniform(
            SENSOR_CONFIG['humidity']['min'],
            SENSOR_CONFIG['humidity']['max']
        )
        self._current_light = random.randint(
            SENSOR_CONFIG['light']['min'],
            SENSOR_CONFIG['light']['max']
        )
        
        # Khoi tao MQTT client
        self.mqtt_client = mqtt.Client(client_id=f"sensor_{node_id}")
        self.mqtt_client.on_connect = self._on_connect
        self.mqtt_client.on_disconnect = self._on_disconnect
        self.mqtt_client.on_publish = self._on_publish
        
        logger.info(f"[{self.node_id}] Khoi tao nut cam bien ao")
    
    def _on_connect(self, client, userdata, flags, rc):
        """Callback khi ket noi thanh cong den MQTT broker."""
        if rc == 0:
            logger.info(f"[{self.node_id}] Da ket noi den MQTT broker")
        else:
            logger.error(f"[{self.node_id}] Ket noi that bai, ma loi: {rc}")
    
    def _on_disconnect(self, client, userdata, rc):
        """Callback khi mat ket noi."""
        logger.warning(f"[{self.node_id}] Mat ket noi MQTT broker")
    
    def _on_publish(self, client, userdata, mid):
        """Callback khi gui tin nhan thanh cong."""
        logger.debug(f"[{self.node_id}] Da gui tin nhan ID: {mid}")
    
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
            self.mqtt_client.loop_start()
            time.sleep(1)  # Cho ket noi on dinh
            return True
        except Exception as e:
            logger.error(f"[{self.node_id}] Loi ket noi: {e}")
            return False
    
    def read_temperature(self) -> float:
        """
        Doc gia tri nhiet do tu cam bien (mo phong).
        
        Mo phong cam bien DHT11/DHT22 voi:
        - Do chinh xac: ±0.5°C
        - Thay doi tu tu theo thoi gian
        
        Returns:
            float: Gia tri nhiet do (°C)
        """
        # Thay doi nhe so voi gia tri truoc (random walk)
        delta = random.gauss(0, SENSOR_CONFIG['temperature']['noise'])
        self._current_temp += delta
        
        # Gioi han trong pham vi hop le
        self._current_temp = max(
            SENSOR_CONFIG['temperature']['min'],
            min(SENSOR_CONFIG['temperature']['max'], self._current_temp)
        )
        
        return round(self._current_temp, 1)
    
    def read_humidity(self) -> float:
        """
        Doc gia tri do am tu cam bien (mo phong).
        
        Mo phong cam bien DHT11/DHT22 voi:
        - Do chinh xac: ±2%
        - Thay doi tu tu theo thoi gian
        
        Returns:
            float: Gia tri do am (%)
        """
        delta = random.gauss(0, SENSOR_CONFIG['humidity']['noise'])
        self._current_humidity += delta
        
        self._current_humidity = max(
            SENSOR_CONFIG['humidity']['min'],
            min(SENSOR_CONFIG['humidity']['max'], self._current_humidity)
        )
        
        return round(self._current_humidity, 1)
    
    def read_light(self) -> int:
        """
        Doc gia tri anh sang tu cam bien (mo phong).
        
        Mo phong cam bien quang tro (LDR) hoac BH1750:
        - Thay doi theo thoi gian trong ngay
        - Them nhieu ngau nhien
        
        Returns:
            int: Cuong do anh sang (lux)
        """
        delta = random.gauss(0, SENSOR_CONFIG['light']['noise'])
        self._current_light += int(delta)
        
        self._current_light = max(
            SENSOR_CONFIG['light']['min'],
            min(SENSOR_CONFIG['light']['max'], self._current_light)
        )
        
        return self._current_light
    
    def collect_data(self) -> Dict[str, Any]:
        """
        Thu thap du lieu tu tat ca cam bien.
        
        Tuong tu chuc nang cua module thu thap du lieu
        trong kien truc nut cam bien (Chuong 4).
        
        Returns:
            Dict chua du lieu cam bien va metadata
        """
        data = {
            'node_id': self.node_id,
            'timestamp': datetime.now().isoformat(),
            'sensors': {
                'temperature': self.read_temperature(),
                'humidity': self.read_humidity(),
                'light': self.read_light()
            }
        }
        return data
    
    def publish_data(self, data: Dict[str, Any]) -> bool:
        """
        Gui du lieu len MQTT broker.
        
        Topic duoc su dung: sensors/{node_id}
        Du lieu duoc dong goi theo dinh dang JSON.
        
        Args:
            data: Du lieu can gui
        
        Returns:
            bool: True neu gui thanh cong
        """
        topic = f"{MQTT_CONFIG['topic_prefix']}/{self.node_id}"
        payload = json.dumps(data)
        
        try:
            result = self.mqtt_client.publish(
                topic,
                payload,
                qos=MQTT_CONFIG['qos']
            )
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                logger.info(
                    f"[{self.node_id}] Gui du lieu: "
                    f"T={data['sensors']['temperature']}°C, "
                    f"H={data['sensors']['humidity']}%, "
                    f"L={data['sensors']['light']}lux"
                )
                return True
            else:
                logger.error(f"[{self.node_id}] Loi gui du lieu: {result.rc}")
                return False
                
        except Exception as e:
            logger.error(f"[{self.node_id}] Exception khi gui: {e}")
            return False
    
    def run(self):
        """
        Vong lap chinh cua nut cam bien.
        
        Thuc hien chu trinh:
        1. Thu thap du lieu
        2. Gui len broker
        3. Cho den chu ky tiep theo
        
        Tuong tu vong lap chinh trong firmware cua nut cam bien thuc.
        """
        if not self.connect():
            logger.error(f"[{self.node_id}] Khong the khoi dong do loi ket noi")
            return
        
        self.is_running = True
        logger.info(f"[{self.node_id}] Bat dau gui du lieu, chu ky: {self.interval}s")
        
        try:
            while self.is_running:
                # Thu thap va gui du lieu
                data = self.collect_data()
                self.publish_data(data)
                
                # Cho den chu ky tiep theo
                time.sleep(self.interval)
                
        except KeyboardInterrupt:
            logger.info(f"[{self.node_id}] Nhan tin hieu dung")
        finally:
            self.stop()
    
    def stop(self):
        """Dung nut cam bien va dong ket noi."""
        self.is_running = False
        self.mqtt_client.loop_stop()
        self.mqtt_client.disconnect()
        logger.info(f"[{self.node_id}] Da dung nut cam bien")


def main():
    """Ham chinh - xu ly tham so dong lenh."""
    parser = argparse.ArgumentParser(
        description='Mo phong nut cam bien ao cho he thong IoT'
    )
    parser.add_argument(
        '--node-id', '-n',
        type=str,
        default='sensor_01',
        help='Dinh danh nut cam bien (mac dinh: sensor_01)'
    )
    parser.add_argument(
        '--interval', '-i',
        type=int,
        default=SENSOR_CONFIG['default_interval'],
        help=f'Chu ky gui du lieu (giay, mac dinh: {SENSOR_CONFIG["default_interval"]})'
    )
    parser.add_argument(
        '--broker', '-b',
        type=str,
        default=MQTT_CONFIG['broker_host'],
        help=f'Dia chi MQTT broker (mac dinh: {MQTT_CONFIG["broker_host"]})'
    )
    
    args = parser.parse_args()
    
    # Cap nhat cau hinh broker neu duoc chi dinh
    if args.broker != MQTT_CONFIG['broker_host']:
        MQTT_CONFIG['broker_host'] = args.broker
    
    print("=" * 60)
    print("MO PHONG NUT CAM BIEN AO (Virtual Sensor Node)")
    print("Hoc phan: Mang cam bien (ELE14102)")
    print("=" * 60)
    print(f"Node ID: {args.node_id}")
    print(f"Chu ky gui: {args.interval} giay")
    print(f"MQTT Broker: {MQTT_CONFIG['broker_host']}:{MQTT_CONFIG['broker_port']}")
    print("=" * 60)
    print("Nhan Ctrl+C de dung...")
    print()
    
    # Khoi tao va chay nut cam bien
    node = VirtualSensorNode(args.node_id, args.interval)
    node.run()


if __name__ == "__main__":
    main()
