# -*- coding: utf-8 -*-
"""
database_handler.py - Xu ly co so du lieu cho he thong IoT
Hoc phan: Mang cam bien (ELE14102)
"""

import sqlite3
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from config import DATABASE_CONFIG, LOG_CONFIG

# =========================
# Logging
# =========================
logging.basicConfig(
    level=getattr(logging, LOG_CONFIG['level']),
    format=LOG_CONFIG['format'],
    datefmt=LOG_CONFIG['date_format']
)
logger = logging.getLogger(__name__)


class DatabaseHandler:
    """Xu ly co so du lieu (SQLite / MySQL)."""

    def __init__(self):
        self.db_type = DATABASE_CONFIG['type']
        self.connection = None
        self._connect()
        self._create_tables()
        logger.info(f"[Database] Khoi tao thanh cong ({self.db_type})")

    # =========================
    # Connection
    # =========================
    def _connect(self):
        if self.db_type == 'sqlite':
            self.connection = sqlite3.connect(
                DATABASE_CONFIG['database'],
                check_same_thread=False
            )
            self.connection.row_factory = sqlite3.Row
            logger.info(f"[Database] Ket noi SQLite: {DATABASE_CONFIG['database']}")
        else:
            raise NotImplementedError("Chi ho tro SQLite trong mo phong")

    def _get_cursor(self):
        """Moi truy van dung 1 cursor rieng (fix Recursive cursor error)."""
        return self.connection.cursor()

    # =========================
    # Create tables
    # =========================
    def _create_tables(self):
        cursor = self._get_cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS sensors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT NOT NULL,
            temperature REAL,
            humidity REAL,
            light INTEGER,
            timestamp TEXT NOT NULL
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            node_id TEXT PRIMARY KEY,
            last_seen TEXT,
            status TEXT DEFAULT 'offline',
            total_messages INTEGER DEFAULT 0
        )
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id TEXT,
            alert_type TEXT,
            value REAL,
            threshold REAL,
            timestamp TEXT NOT NULL
        )
        """)

        self.connection.commit()
        cursor.close()

    # =========================
    # Insert sensor data
    # =========================
    def insert_sensor_data(
        self,
        node_id: str,
        temperature: float,
        humidity: float,
        light: int,
        timestamp: Optional[datetime] = None
    ) -> bool:

        if timestamp is None:
            timestamp = datetime.now().isoformat()

        cursor = self._get_cursor()

        try:
            cursor.execute("""
                INSERT INTO sensors (node_id, temperature, humidity, light, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (node_id, temperature, humidity, light, timestamp))

            # Node status (GIU NGUYEN LOGIC CU)
            cursor.execute("""
                INSERT OR IGNORE INTO nodes (node_id, last_seen, status, total_messages)
                VALUES (?, ?, 'online', 0)
            """, (node_id, timestamp))

            cursor.execute("""
                UPDATE nodes
                SET last_seen = ?, status = 'online', total_messages = total_messages + 1
                WHERE node_id = ?
            """, (timestamp, node_id))

            self.connection.commit()
            return True

        except Exception as e:
            logger.error(f"[Database] Loi luu du lieu: {e}")
            self.connection.rollback()
            return False
        finally:
            cursor.close()

    # =========================
    # Queries
    # =========================
    def get_latest_data(self, limit: int = 10) -> List[Dict[str, Any]]:
        cursor = self._get_cursor()
        try:
            cursor.execute("""
                SELECT node_id, temperature, humidity, light, timestamp
                FROM sensors
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def get_data_by_node(self, node_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        cursor = self._get_cursor()
        try:
            cursor.execute("""
                SELECT temperature, humidity, light, timestamp
                FROM sensors
                WHERE node_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (node_id, limit))
            rows = cursor.fetchall()
            return [dict(r) for r in reversed(rows)]
        finally:
            cursor.close()

    def get_all_nodes(self) -> List[Dict[str, Any]]:
        cursor = self._get_cursor()
        try:
            cursor.execute("SELECT * FROM nodes ORDER BY last_seen DESC")
            nodes = []
            for row in cursor.fetchall():
                node = dict(row)
                if node['last_seen']:
                    last = datetime.fromisoformat(node['last_seen'])
                    if datetime.now() - last > timedelta(seconds=30):
                        node['status'] = 'offline'
                nodes.append(node)
            return nodes
        finally:
            cursor.close()

    def get_statistics(self, node_id: str = None, hours: int = 1) -> Dict[str, Any]:
        cursor = self._get_cursor()
        since = (datetime.now() - timedelta(hours=hours)).isoformat()

        if node_id:
            sql = """
            SELECT
                MIN(temperature) temp_min, MAX(temperature) temp_max, AVG(temperature) temp_avg,
                MIN(humidity) humi_min, MAX(humidity) humi_max, AVG(humidity) humi_avg,
                MIN(light) light_min, MAX(light) light_max, AVG(light) light_avg,
                COUNT(*) total_records
            FROM sensors WHERE node_id = ? AND timestamp > ?
            """
            params = (node_id, since)
        else:
            sql = """
            SELECT
                MIN(temperature) temp_min, MAX(temperature) temp_max, AVG(temperature) temp_avg,
                MIN(humidity) humi_min, MAX(humidity) humi_max, AVG(humidity) humi_avg,
                MIN(light) light_min, MAX(light) light_max, AVG(light) light_avg,
                COUNT(*) total_records
            FROM sensors WHERE timestamp > ?
            """
            params = (since,)

        try:
            cursor.execute(sql, params)
            row = cursor.fetchone()
            return dict(row) if row else {}
        finally:
            cursor.close()
