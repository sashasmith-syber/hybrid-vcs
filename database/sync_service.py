#!/usr/bin/env python3
"""
Hybrid VCS Supabase Sync Service
Handles bidirectional synchronization between local SQLite and Supabase PostgreSQL
"""

import os
import sys
import json
import sqlite3
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from contextlib import contextmanager
import hashlib

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='{"time": "%(asctime)s", "level": "%(levelname)s", "component": "%(name)s", "message": "%(message)s"}'
)
logger = logging.getLogger('supabase_sync')

# Try to import supabase
try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    logger.warning("Supabase client not available. Install with: pip install supabase")
    SUPABASE_AVAILABLE = False

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor, execute_values
    PSYCOPG2_AVAILABLE = True
except ImportError:
    logger.warning("psycopg2 not available. Install with: pip install psycopg2-binary")
    PSYCOPG2_AVAILABLE = False


@dataclass
class SyncConfig:
    """Configuration for sync service"""
    supabase_url: str
    supabase_key: str
    local_db_path: str = "./hybrid_repo/state.db"
    spider_db_path: str = "./spider_data.db"
    compliance_db_path: str = "./compliance.db"
    batch_size: int = 1000
    sync_interval_seconds: int = 300
    conflict_resolution: str = "timestamp_wins"  # timestamp_wins, local_wins, remote_wins
    enable_realtime: bool = True
    tables_to_sync: List[str] = None
    
    def __post_init__(self):
        if self.tables_to_sync is None:
            self.tables_to_sync = [
                "vcs_snapshots",
                "crawl_data", 
                "compliance_records",
                "spider_sessions",
                "file_commits",
                "subprocessors"
            ]


class SupabaseSyncService:
    """Service for synchronizing data between local SQLite and Supabase"""
    
    def __init__(self, config: SyncConfig):
        self.config = config
        self.supabase: Optional[Client] = None
        self.pg_conn = None
        self._last_sync_times: Dict[str, datetime] = {}
        self._setup_connections()
        
    def _setup_connections(self):
        """Initialize database connections"""
        # Local SQLite connections
        self.local_dbs = {
            'vcs': sqlite3.connect(self.config.local_db_path),
            'spider': sqlite3.connect(self.config.spider_db_path) if os.path.exists(self.config.spider_db_path) else None,
            'compliance': sqlite3.connect(self.config.compliance_db_path) if os.path.exists(self.config.compliance_db_path) else None
        }
        
        # Supabase connection
        if SUPABASE_AVAILABLE and self.config.supabase_url:
            try:
                self.supabase = create_client(self.config.supabase_url, self.config.supabase_key)
                logger.info("Supabase client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Supabase client: {e}")
                
        # Direct PostgreSQL connection (fallback)
        if PSYCOPG2_AVAILABLE:
            try:
                # Parse connection details from config
                self.pg_conn = psycopg2.connect(
                    host=os.getenv('SUPABASE_DB_HOST', 'localhost'),
                    port=os.getenv('SUPABASE_DB_PORT', '5432'),
                    database=os.getenv('SUPABASE_DB_NAME', 'postgres'),
                    user=os.getenv('SUPABASE_DB_USER', 'postgres'),
                    password=os.getenv('SUPABASE_DB_PASSWORD', '')
                )
                logger.info("PostgreSQL connection established")
            except Exception as e:
                logger.warning(f"Could not connect to PostgreSQL directly: {e}")
    
    def _get_table_hash(self, data: List[Dict]) -> str:
        """Generate hash for data batch to detect changes"""
        content = json.dumps(data, sort_keys=True, default=str)
        return hashlib.md5(content.encode()).hexdigest()
    
    def _sqlite_to_postgres_type(self, value: Any) -> Any:
        """Convert SQLite types to PostgreSQL compatible types"""
        if isinstance(value, bool):
            return value
        if isinstance(value, (list, dict)):
            return json.dumps(value)
        return value
    
    def _fetch_local_data(self, table_name: str, since: Optional[datetime] = None) -> List[Dict]:
        """Fetch data from local SQLite databases"""
        data = []
        
        if table_name == "vcs_snapshots":
            conn = self.local_dbs.get('vcs')
            if conn:
                cursor = conn.cursor()
                query = "SELECT key, created_at, data FROM state"
                if since:
                    query += f" WHERE created_at > '{since.isoformat()}'"
                cursor.execute(query)
                for row in cursor.fetchall():
                    data.append({
                        "key": row[0],
                        "created_at": row[1],
                        "data": json.loads(row[2]) if isinstance(row[2], str) else row[2],
                        "data_size_bytes": len(row[2]) if row[2] else 0
                    })
                    
        elif table_name == "file_commits":
            conn = self.local_dbs.get('vcs')
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT file_hash, commit_hash FROM file_commits")
                for row in cursor.fetchall():
                    data.append({
                        "file_hash": row[0],
                        "commit_hash": row[1]
                    })
                    
        elif table_name == "crawl_data":
            conn = self.local_dbs.get('spider')
            if conn:
                cursor = conn.cursor()
                query = "SELECT * FROM pages"
                if since:
                    query += f" WHERE crawl_time > '{since.isoformat()}'"
                cursor.execute(query)
                columns = [description[0] for description in cursor.description]
                for row in cursor.fetchall():
                    row_dict = dict(zip(columns, row))
                    # Convert links_found from JSON string to list
                    if 'links_found' in row_dict and row_dict['links_found']:
                        try:
                            row_dict['links_found'] = json.loads(row_dict['links_found'])
                        except:
                            row_dict['links_found'] = []
                    data.append(row_dict)
                    
        elif table_name == "spider_sessions":
            conn = self.local_dbs.get('spider')
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM crawl_sessions")
                columns = [description[0] for description in cursor.description]
                for row in cursor.fetchall():
                    data.append(dict(zip(columns, row)))
                    
        elif table_name == "subprocessors":
            conn = self.local_dbs.get('compliance')
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM subprocessors")
                columns = [description[0] for description in cursor.description]
                for row in cursor.fetchall():
                    data.append(dict(zip(columns, row)))
        
        return data
    
    def _sync_to_supabase(self, table_name: str, data: List[Dict]) -> Dict[str, Any]:
        """Sync data to Supabase PostgreSQL"""
        if not data:
            return {"status": "no_data", "records_processed": 0}
            
        results = {
            "status": "success",
            "records_processed": 0,
            "records_inserted": 0,
            "records_updated": 0,
            "errors": []
        }
        
        try:
            if self.supabase:
                # Use Supabase client
                for batch in self._batch_data(data, self.config.batch_size):
                    try:
                        response = self.supabase.table(table_name).upsert(batch).execute()
                        results["records_processed"] += len(batch)
                    except Exception as e:
                        logger.error(f"Error upserting to {table_name}: {e}")
                        results["errors"].append(str(e))
                        
            elif self.pg_conn:
                # Use direct PostgreSQL connection
                cursor = self.pg_conn.cursor()
                
                # Prepare columns from first record
                if data:
                    columns = list(data[0].keys())
                    columns_str = ', '.join(columns)
                    placeholders = ', '.join(['%s'] * len(columns))
                    
                    # Build upsert query
                    update_cols = [f"{col} = EXCLUDED.{col}" for col in columns if col != 'id']
                    update_str = ', '.join(update_cols)
                    
                    query = f"""
                        INSERT INTO {table_name} ({columns_str})
                        VALUES ({placeholders})
                        ON CONFLICT (id) DO UPDATE SET {update_str}
                    """
                    
                    for batch in self._batch_data(data, self.config.batch_size):
                        values = [
                            tuple(self._sqlite_to_postgres_type(record.get(col)) for col in columns)
                            for record in batch
                        ]
                        execute_values(cursor, query, values, page_size=len(batch))
                        results["records_processed"] += len(batch)
                        
                self.pg_conn.commit()
                cursor.close()
                
        except Exception as e:
            logger.error(f"Sync to Supabase failed for {table_name}: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
            
        return results
    
    def _fetch_from_supabase(self, table_name: str, since: Optional[datetime] = None) -> List[Dict]:
        """Fetch data from Supabase PostgreSQL"""
        data = []
        
        try:
            if self.supabase:
                query = self.supabase.table(table_name).select("*")
                if since:
                    query = query.gt("created_at", since.isoformat())
                response = query.execute()
                data = response.data
                
            elif self.pg_conn:
                cursor = self.pg_conn.cursor(cursor_factory=RealDictCursor)
                query = f"SELECT * FROM {table_name}"
                if since:
                    query += f" WHERE created_at > '{since.isoformat()}'"
                cursor.execute(query)
                data = cursor.fetchall()
                cursor.close()
                
        except Exception as e:
            logger.error(f"Error fetching from Supabase {table_name}: {e}")
            
        return data
    
    def _batch_data(self, data: List[Dict], batch_size: int):
        """Generator to yield data in batches"""
        for i in range(0, len(data), batch_size):
            yield data[i:i + batch_size]
    
    def sync_table(self, table_name: str, direction: str = "bidirectional") -> Dict[str, Any]:
        """
        Sync a single table
        
        Args:
            table_name: Name of the table to sync
            direction: "to_supabase", "from_supabase", or "bidirectional"
        """
        logger.info(f"Starting sync for table: {table_name} (direction: {direction})")
        
        results = {
            "table": table_name,
            "direction": direction,
            "local_records": 0,
            "remote_records": 0,
            "synced_to_remote": 0,
            "synced_to_local": 0,
            "conflicts": 0,
            "errors": []
        }
        
        last_sync = self._last_sync_times.get(table_name)
        
        try:
            if direction in ["to_supabase", "bidirectional"]:
                # Push local data to Supabase
                local_data = self._fetch_local_data(table_name, last_sync)
                results["local_records"] = len(local_data)
                
                if local_data:
                    sync_result = self._sync_to_supabase(table_name, local_data)
                    results["synced_to_remote"] = sync_result["records_processed"]
                    if sync_result["errors"]:
                        results["errors"].extend(sync_result["errors"])
            
            if direction in ["from_supabase", "bidirectional"]:
                # Pull data from Supabase
                remote_data = self._fetch_from_supabase(table_name, last_sync)
                results["remote_records"] = len(remote_data)
                results["synced_to_local"] = len(remote_data)
                # TODO: Implement local SQLite updates from remote data
                
            # Update last sync time
            self._last_sync_times[table_name] = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Sync failed for {table_name}: {e}")
            results["errors"].append(str(e))
            
        logger.info(f"Sync completed for {table_name}: {results}")
        return results
    
    def sync_all(self, direction: str = "bidirectional") -> Dict[str, Any]:
        """Sync all configured tables"""
        logger.info(f"Starting full sync (direction: {direction})")
        
        all_results = {
            "sync_start_time": datetime.utcnow().isoformat(),
            "direction": direction,
            "tables": {}
        }
        
        for table_name in self.config.tables_to_sync:
            try:
                result = self.sync_table(table_name, direction)
                all_results["tables"][table_name] = result
            except Exception as e:
                logger.error(f"Failed to sync {table_name}: {e}")
                all_results["tables"][table_name] = {"error": str(e)}
        
        all_results["sync_end_time"] = datetime.utcnow().isoformat()
        
        return all_results
    
    async def start_continuous_sync(self):
        """Start continuous sync loop"""
        logger.info(f"Starting continuous sync (interval: {self.config.sync_interval_seconds}s)")
        
        while True:
            try:
                results = self.sync_all("bidirectional")
                logger.info(f"Sync cycle completed: {results['sync_end_time']}")
            except Exception as e:
                logger.error(f"Sync cycle failed: {e}")
            
            await asyncio.sleep(self.config.sync_interval_seconds)
    
    def record_system_metrics(self):
        """Record system metrics for Grafana"""
        metrics = []
        
        # Database sizes
        for db_name, conn in self.local_dbs.items():
            if conn:
                cursor = conn.cursor()
                cursor.execute("SELECT page_count * page_size as size FROM pragma_page_count(), pragma_page_size()")
                size_row = cursor.fetchone()
                if size_row:
                    metrics.append({
                        "metric_name": f"local_db_size_bytes",
                        "metric_value": size_row[0],
                        "metric_type": "gauge",
                        "labels": {"database": db_name}
                    })
        
        # Table row counts
        for table_name in self.config.tables_to_sync:
            local_data = self._fetch_local_data(table_name)
            metrics.append({
                "metric_name": f"table_row_count",
                "metric_value": len(local_data),
                "metric_type": "gauge",
                "labels": {"table": table_name, "source": "local"}
            })
        
        # Push metrics to Supabase
        if metrics and self.supabase:
            try:
                self.supabase.table("system_metrics").insert(metrics).execute()
                logger.info(f"Recorded {len(metrics)} system metrics")
            except Exception as e:
                logger.error(f"Failed to record metrics: {e}")
    
    def close(self):
        """Close all database connections"""
        for conn in self.local_dbs.values():
            if conn:
                conn.close()
        if self.pg_conn:
            self.pg_conn.close()
        logger.info("All database connections closed")


def _expand_env_vars(value: Any) -> Any:
    """Recursively expand ${VAR} placeholders in loaded JSON config."""
    if isinstance(value, str):
        expanded = os.path.expandvars(value)
        return "" if expanded == value and value.startswith("${") and value.endswith("}") else expanded
    if isinstance(value, dict):
        return {k: _expand_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env_vars(item) for item in value]
    return value


def load_config_from_file(config_path: str = "config/supabase_config.json") -> SyncConfig:
    """Load sync configuration from JSON file with env var interpolation."""
    with open(config_path, 'r') as f:
        config_data = _expand_env_vars(json.load(f))

    # Get Supabase credentials from environment or interpolated config
    supabase_url = os.getenv('SUPABASE_URL') or config_data['supabase']['url']
    supabase_key = os.getenv('SUPABASE_SERVICE_ROLE_KEY') or config_data['supabase']['service_role_key']
    
    sync_settings = config_data.get('sync_settings', {})
    
    return SyncConfig(
        supabase_url=supabase_url,
        supabase_key=supabase_key,
        batch_size=sync_settings.get('batch_size', 1000),
        sync_interval_seconds=sync_settings.get('sync_interval_seconds', 300),
        conflict_resolution=sync_settings.get('conflict_resolution', 'timestamp_wins'),
        enable_realtime=sync_settings.get('enable_realtime', True),
        tables_to_sync=sync_settings.get('tables_to_sync')
    )


async def main():
    """Main entry point for sync service"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Hybrid VCS Supabase Sync Service')
    parser.add_argument('--config', default='config/supabase_config.json', help='Config file path')
    parser.add_argument('--mode', choices=['once', 'continuous', 'metrics'], default='once',
                       help='Sync mode: once, continuous, or metrics only')
    parser.add_argument('--direction', choices=['to_supabase', 'from_supabase', 'bidirectional'],
                       default='bidirectional', help='Sync direction')
    parser.add_argument('--table', help='Specific table to sync (default: all)')
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config_from_file(args.config)
    service = SupabaseSyncService(config)
    
    try:
        if args.mode == 'once':
            if args.table:
                result = service.sync_table(args.table, args.direction)
            else:
                result = service.sync_all(args.direction)
            print(json.dumps(result, indent=2, default=str))
            
        elif args.mode == 'continuous':
            await service.start_continuous_sync()
            
        elif args.mode == 'metrics':
            service.record_system_metrics()
            
    except KeyboardInterrupt:
        logger.info("Sync service stopped by user")
    finally:
        service.close()


if __name__ == "__main__":
    asyncio.run(main())
