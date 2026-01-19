import os
import sys

# Attempt to import sqlcipher tailored library, fallback to standard sqlite3 with warning
try:
    from pysqlcipher3 import dbapi2 as sqlite3
    ENCRYPTION_SUPPORTED = True
except ImportError:
    import sqlite3
    ENCRYPTION_SUPPORTED = False

class SafeStorage:
    def __init__(self, db_path: str, encryption_key: str):
        self.db_path = db_path
        self.key = encryption_key
        self.conn = None
        
        if not ENCRYPTION_SUPPORTED:
            print("WARNING: 'pysqlcipher3' not found. Data will be stored WITHOUT encryption.")
            print("To fix: pip install pysqlcipher3 (requires OpenSSL and build tools)")

        self._connect()
        self._init_db()

    def _connect(self):
        self.conn = sqlite3.connect(self.db_path)
        if ENCRYPTION_SUPPORTED:
            self.conn.execute(f"PRAGMA key='{self.key}'")
            self.conn.execute("PRAGMA cipher_compatibility = 3") # Example setting

    def _init_db(self):
        cursor = self.conn.cursor()
        # Create generalized entities table to store our scraped data as JSON or simplified schema
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS entities (
                id TEXT PRIMARY KEY,
                type TEXT,
                data TEXT, -- JSON blob
                extraction_date TEXT
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS relations (
                source_id TEXT,
                target_id TEXT,
                relation_type TEXT,
                weight REAL
            )
        ''')
        self.conn.commit()

    def save_entity(self, entity_id, entity_type, data_json):
        cursor = self.conn.cursor()
        cursor.execute('INSERT OR REPLACE INTO entities (id, type, data, extraction_date) VALUES (?, ?, ?, datetime("now"))', 
                       (entity_id, entity_type, data_json))
        self.conn.commit()

    def close(self):
        if self.conn:
            self.conn.close()

    # Additional CRUD methods as needed
