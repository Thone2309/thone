# -*- coding: utf-8 -*-
"""
web_dashboard.py - Web Dashboard hien thi du lieu cam bien
Hoc phan: Mang cam bien (ELE14102)

Module nay cung cap giao dien web de:
- Hien thi du lieu cam bien thoi gian thuc
- Bieu do truc quan hoa
- Trang thai cac nut cam bien
- Lich su canh bao

Lien quan den noi dung Chuong 5: Ung dung trong IoT
- Giao dien nguoi dung (User Application)
- Tich hop he thong IoT hoan chinh

Su dung:
    python web_dashboard.py
    Truy cap: http://localhost:5000
"""

import json
import logging
from datetime import datetime
from flask import Flask, render_template, jsonify, request

from config import WEB_CONFIG, LOG_CONFIG
from database_handler import DatabaseHandler

# Cau hinh logging
logging.basicConfig(
    level=getattr(logging, LOG_CONFIG['level']),
    format=LOG_CONFIG['format'],
    datefmt=LOG_CONFIG['date_format']
)
logger = logging.getLogger(__name__)

# Khoi tao Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'iot_sensor_network_ele14102'

# Khoi tao database handler
db = DatabaseHandler()


@app.route('/')
def index():
    """Trang chu - hien thi dashboard."""
    return render_template('dashboard.html')


@app.route('/api/latest')
def api_latest():
    """
    API lay du lieu moi nhat.
    
    Returns:
        JSON: Danh sach du lieu cam bien moi nhat
    """
    limit = request.args.get('limit', 20, type=int)
    data = db.get_latest_data(limit)
    return jsonify(data)


@app.route('/api/nodes')
def api_nodes():
    """
    API lay danh sach cac nut cam bien.
    
    Returns:
        JSON: Thong tin cac node dang hoat dong
    """
    nodes = db.get_all_nodes()
    return jsonify(nodes)


@app.route('/api/node/<node_id>')
def api_node_data(node_id):
    """
    API lay du lieu cua mot nut cam bien cu the.
    
    Args:
        node_id: Dinh danh nut cam bien
    
    Returns:
        JSON: Du lieu lich su cua node
    """
    limit = request.args.get('limit', WEB_CONFIG['max_data_points'], type=int)
    data = db.get_data_by_node(node_id, limit)
    return jsonify(data)


@app.route('/api/statistics')
def api_statistics():
    """
    API lay thong ke du lieu.
    
    Returns:
        JSON: Thong ke min, max, avg cua cac cam bien
    """
    node_id = request.args.get('node_id', None)
    hours = request.args.get('hours', 1, type=int)
    stats = db.get_statistics(node_id, hours)
    return jsonify(stats)


@app.route('/api/chart/<node_id>')
def api_chart_data(node_id):
    """
    API lay du lieu cho bieu do.
    
    Args:
        node_id: Dinh danh nut cam bien
    
    Returns:
        JSON: Du lieu dinh dang cho Chart.js
    """
    limit = request.args.get('limit', WEB_CONFIG['max_data_points'], type=int)
    raw_data = db.get_data_by_node(node_id, limit)
    
    # Chuyen doi sang dinh dang Chart.js
    chart_data = {
        'labels': [],
        'temperature': [],
        'humidity': [],
        'light': []
    }
    
    for record in raw_data:
        # Format timestamp cho hien thi
        timestamp = record.get('timestamp', '')
        if isinstance(timestamp, str):
            try:
                dt = datetime.fromisoformat(timestamp)
                chart_data['labels'].append(dt.strftime('%H:%M:%S'))
            except:
                chart_data['labels'].append(timestamp)
        else:
            chart_data['labels'].append(str(timestamp))
        
        chart_data['temperature'].append(record.get('temperature', 0))
        chart_data['humidity'].append(record.get('humidity', 0))
        chart_data['light'].append(record.get('light', 0))
    
    return jsonify(chart_data)


def main():
    """Ham chinh - khoi dong Flask web server."""
    print("=" * 60)
    print("WEB DASHBOARD - HE THONG IoT")
    print("Hoc phan: Mang cam bien (ELE14102)")
    print("=" * 60)
    print(f"Truy cap: http://localhost:{WEB_CONFIG['port']}")
    print("=" * 60)
    print("Nhan Ctrl+C de dung...")
    print()
    
    app.run(
        host=WEB_CONFIG['host'],
        port=WEB_CONFIG['port'],
        debug=WEB_CONFIG['debug']
    )


if __name__ == "__main__":
    main()
