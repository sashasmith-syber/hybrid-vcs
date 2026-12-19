#!/usr/bin/env python3
"""
Migration Utility: SQLite to Supabase PostgreSQL
Handles migration of existing Hybrid VCS data from local SQLite to Supabase
"""

import os
import sys
import json
import sqlite3
import argparse
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('migration')

try:
    import psycopg2
    from psycopg2.extras import execute_values, RealDictCursor
    PSYCOPG2_AVAILABLE = True
except ImportError:
    PSYCOPG2_AVAILABLE = False
    logger.warning("psycopg2 not available. Install with: pip install psycopg2-binary")

try:
    from supabase import create_client, Client
    SUPABASE_AVAILABLE = True
except ImportError:
    SUPABASE_AVAILABLE = False


class MigrationManager:
    """Manages migration from SQLite to Supabase PostgreSQL"""
    
    def __init__(self, 
                 sqlite_paths: Dict[str, str],
                 supabase_url: Optional[str] = None,
                 supabase_key: Optional[str] = None,
                 pg_connection_string: Optional[str] = None):
        self.sqlite_paths = sqlite_paths
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        self.pg_connection_string = pg_connection_string
        self.supabase: Optional[Client] = None
        self.pg_conn = None
        self.migration_stats = {}
        
        self._setup_connections()
    
    def _setup_connections(self):
        """Setup database connections"""
        # Connect to SQLite databases
        self.sqlite_connections = {}
        for name, path in self.sqlite_paths.items():
            if os.path.exists(path):
                try:
                    self.sqlite_connections[name] = sqlite3.connect(path)
                    logger.info(f"Connected to SQLite: {name} ({path})")
                except Exception as e:
                    logger.error(f"Failed to connect to {name} at {path}: {e}")
            else:
                logger.warning(f"SQLite database not found: {path}")
        
        # Connect to Supabase/PostgreSQL
        if SUPABASE_AVAILABLE and self.supabase_url:
            try:
                self.supabase = create_client(self.supabase_url, self.supabase_key)
                logger.info("Connected to Supabase")
            except Exception as e:
                logger.error(f"Failed to connect to Supabase: {e}")
        
        if PSYCOPG2_AVAILABLE and self.pg_connection_string:
            try:
                self.pg_conn = psycopg2.connect(self.pg_connection_string)
                logger.info("Connected to PostgreSQL")
            except Exception as e:
                logger.error(f"Failed to connect to PostgreSQL: {e}")
    
    def _get_sqlite_data(self, db_name: str, table: str, query: Optional[str] = None) -> List[Dict]:
        """Fetch data from SQLite database"""
        conn = self.sqlite_connections.get(db_name)
        if not conn:
            return []
        
        cursor = conn.cursor()
        if query:
            cursor.execute(query)
        else:
            cursor.execute(f"SELECT * FROM {table}")
        
        columns = [description[0] for description in cursor.description]
        rows = cursor.fetchall()
        
        return [dict(zip(columns, row)) for row in rows]
    
    def _transform_vcs_snapshots(self, data: List[Dict]) -> List[Dict]:
        """Transform VCS state data for PostgreSQL"""
        transformed = []
        for row in data:
            try:
                data_json = json.loads(row['data']) if isinstance(row['data'], str) else row['data']
            except:
                data_json = {}
            
            transformed.append({
                "key": row['key'],
                "created_at": row.get('created_at', datetime.utcnow().isoformat()),
                "data": json.dumps(data_json),
                "data_size_bytes": len(row['data']) if row.get('data') else 0,
                "created_date": datetime.utcnow().date()
            })
        return transformed
    
    def _transform_crawl_data(self, data: List[Dict]) -> List[Dict]:
        """Transform spider crawl data for PostgreSQL"""
        transformed = []
        for row in data:
            links = []
            if row.get('links_found'):
                try:
                    links = json.loads(row['links_found'])
                except:
                    links = row['links_found'].split(',') if isinstance(row['links_found'], str) else []
            
            transformed.append({
                "url": row['url'],
                "title": row.get('title', 'No Title'),
                "content_hash": row.get('content_hash', ''),
                "content_length": row.get('content_length', 0),
                "status_code": row.get('status_code', 200),
                "crawl_time": row.get('crawl_time', datetime.utcnow().isoformat()),
                "depth": row.get('depth', 0),
                "parent_url": row.get('parent_url'),
                "links_found": json.dumps(links),
                "metadata": json.dumps({}),
                "created_date": datetime.utcnow().date()
            })
        return transformed
    
    def _transform_spider_sessions(self, data: List[Dict]) -> List[Dict]:
        """Transform spider session data for PostgreSQL"""
        transformed = []
        for row in data:
            config = {}
            if row.get('config'):
                try:
                    config = json.loads(row['config'])
                except:
                    pass
            
            start_time = row.get('start_time', datetime.utcnow().isoformat())
            end_time = row.get('end_time')
            
            total_seconds = 0
            if end_time and start_time:
                try:
                    start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                    end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                    total_seconds = int((end_dt - start_dt).total_seconds())
                except:
                    pass
            
            transformed.append({
                "session_id": row.get('id'),
                "start_time": start_time,
                "end_time": end_time,
                "pages_crawled": row.get('pages_crawled', 0),
                "pages_failed": row.get('pages_failed', 0),
                "config": json.dumps(config),
                "status": row.get('status', 'completed'),
                "total_time_seconds": total_seconds,
                "created_date": datetime.utcnow().date()
            })
        return transformed
    
    def _transform_file_commits(self, data: List[Dict]) -> List[Dict]:
        """Transform file commit data for PostgreSQL"""
        transformed = []
        for row in data:
            transformed.append({
                "file_hash": row['file_hash'],
                "commit_hash": row['commit_hash'],
                "created_at": datetime.utcnow().isoformat()
            })
        return transformed
    
    def _insert_to_postgres(self, table: str, data: List[Dict], batch_size: int = 1000) -> Dict:
        """Insert data into PostgreSQL"""
        if not data:
            return {"status": "no_data", "inserted": 0}
        
        results = {"status": "success", "inserted": 0, "errors": []}
        
        try:
            if self.supabase:
                # Use Supabase client
                for i in range(0, len(data), batch_size):
                    batch = data[i:i+batch_size]
                    try:
                        response = self.supabase.table(table).insert(batch).execute()
                        results["inserted"] += len(batch)
                    except Exception as e:
                        logger.error(f"Error inserting batch to {table}: {e}")
                        results["errors"].append(str(e))
                        
            elif self.pg_conn:
                # Use direct PostgreSQL
                cursor = self.pg_conn.cursor()
                
                # Get columns from first record
                columns = list(data[0].keys())
                columns_str = ', '.join([f'"{col}"' for col in columns])
                placeholders = ', '.join(['%s'] * len(columns))
                
                query = f'INSERT INTO {table} ({columns_str}) VALUES ({placeholders}) ON CONFLICT DO NOTHING'
                
                for i in range(0, len(data), batch_size):
                    batch = data[i:i+batch_size]
                    values = [tuple(record.get(col) for col in columns) for record in batch]
                    
                    try:
                        execute_values(cursor, query, values, page_size=len(batch))
                        results["inserted"] += len(batch)
                    except Exception as e:
                        logger.error(f"Error inserting batch to {table}: {e}")
                        results["errors"].append(str(e))
                
                self.pg_conn.commit()
                cursor.close()
            else:
                results["status"] = "no_connection"
                results["errors"].append("No database connection available")
                
        except Exception as e:
            logger.error(f"Failed to insert to {table}: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    def migrate_vcs_snapshots(self) -> Dict:
        """Migrate VCS snapshots from state.db"""
        logger.info("Migrating VCS snapshots...")
        
        data = self._get_sqlite_data('vcs', 'state')
        if not data:
            logger.warning("No VCS snapshots found")
            return {"status": "no_data", "count": 0}
        
        transformed = self._transform_vcs_snapshots(data)
        results = self._insert_to_postgres('vcs_snapshots', transformed)
        
        logger.info(f"Migrated {results['inserted']} VCS snapshots")
        return results
    
    def migrate_file_commits(self) -> Dict:
        """Migrate file commits from state.db"""
        logger.info("Migrating file commits...")
        
        data = self._get_sqlite_data('vcs', 'file_commits')
        if not data:
            logger.warning("No file commits found")
            return {"status": "no_data", "count": 0}
        
        transformed = self._transform_file_commits(data)
        results = self._insert_to_postgres('file_commits', transformed)
        
        logger.info(f"Migrated {results['inserted']} file commits")
        return results
    
    def migrate_crawl_data(self) -> Dict:
        """Migrate crawl data from spider_data.db"""
        logger.info("Migrating crawl data...")
        
        data = self._get_sqlite_data('spider', 'pages')
        if not data:
            logger.warning("No crawl data found")
            return {"status": "no_data", "count": 0}
        
        transformed = self._transform_crawl_data(data)
        results = self._insert_to_postgres('crawl_data', transformed)
        
        logger.info(f"Migrated {results['inserted']} crawl records")
        return results
    
    def migrate_spider_sessions(self) -> Dict:
        """Migrate spider sessions from spider_data.db"""
        logger.info("Migrating spider sessions...")
        
        data = self._get_sqlite_data('spider', 'crawl_sessions')
        if not data:
            logger.warning("No spider sessions found")
            return {"status": "no_data", "count": 0}
        
        transformed = self._transform_spider_sessions(data)
        results = self._insert_to_postgres('spider_sessions', transformed)
        
        logger.info(f"Migrated {results['inserted']} spider sessions")
        return results
    
    def migrate_compliance_data(self) -> Dict:
        """Migrate compliance data from compliance.db"""
        logger.info("Migrating compliance data...")
        
        results = {}
        
        # Migrate subprocessors
        subprocessor_data = self._get_sqlite_data('compliance', 'subprocessors')
        if subprocessor_data:
            results['subprocessors'] = self._insert_to_postgres('subprocessors', subprocessor_data)
            logger.info(f"Migrated {results['subprocessors']['inserted']} subprocessors")
        
        # Migrate processing activities
        activity_data = self._get_sqlite_data('compliance', 'data_processing_activities')
        if activity_data:
            results['activities'] = self._insert_to_postgres('data_processing_activities', activity_data)
            logger.info(f"Migrated {results['activities']['inserted']} processing activities")
        
        # Migrate data transfers
        transfer_data = self._get_sqlite_data('compliance', 'data_transfers')
        if transfer_data:
            results['transfers'] = self._insert_to_postgres('data_transfers', transfer_data)
            logger.info(f"Migrated {results['transfers']['inserted']} data transfers")
        
        return results
    
    def run_full_migration(self) -> Dict:
        """Run complete migration of all data"""
        logger.info("=" * 60)
        logger.info("Starting full migration to Supabase")
        logger.info("=" * 60)
        
        start_time = datetime.utcnow()
        
        results = {
            "start_time": start_time.isoformat(),
            "migrations": {}
        }
        
        # VCS data
        try:
            results["migrations"]["vcs_snapshots"] = self.migrate_vcs_snapshots()
            results["migrations"]["file_commits"] = self.migrate_file_commits()
        except Exception as e:
            logger.error(f"VCS migration failed: {e}")
            results["migrations"]["vcs_error"] = str(e)
        
        # Spider data
        try:
            results["migrations"]["crawl_data"] = self.migrate_crawl_data()
            results["migrations"]["spider_sessions"] = self.migrate_spider_sessions()
        except Exception as e:
            logger.error(f"Spider migration failed: {e}")
            results["migrations"]["spider_error"] = str(e)
        
        # Compliance data
        try:
            results["migrations"]["compliance"] = self.migrate_compliance_data()
        except Exception as e:
            logger.error(f"Compliance migration failed: {e}")
            results["migrations"]["compliance_error"] = str(e)
        
        end_time = datetime.utcnow()
        results["end_time"] = end_time.isoformat()
        results["duration_seconds"] = (end_time - start_time).total_seconds()
        
        # Calculate totals
        total_inserted = 0
        for migration in results["migrations"].values():
            if isinstance(migration, dict) and "inserted" in migration:
                total_inserted += migration["inserted"]
        
        results["total_records_migrated"] = total_inserted
        
        logger.info("=" * 60)
        logger.info(f"Migration completed in {results['duration_seconds']:.2f} seconds")
        logger.info(f"Total records migrated: {total_inserted}")
        logger.info("=" * 60)
        
        return results
    
    def verify_migration(self) -> Dict:
        """Verify migrated data"""
        logger.info("Verifying migration...")
        
        verification = {}
        
        if self.pg_conn:
            cursor = self.pg_conn.cursor()
            tables = [
                'vcs_snapshots', 'file_commits', 'crawl_data', 
                'spider_sessions', 'subprocessors'
            ]
            
            for table in tables:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    verification[table] = {"row_count": count, "status": "ok"}
                except Exception as e:
                    verification[table] = {"row_count": 0, "status": "error", "error": str(e)}
            
            cursor.close()
        
        return verification
    
    def close(self):
        """Close all connections"""
        for conn in self.sqlite_connections.values():
            conn.close()
        if self.pg_conn:
            self.pg_conn.close()
        logger.info("All connections closed")


def _expand_env_vars(value):
    """Recursively expand ${VAR} placeholders in loaded JSON config."""
    if isinstance(value, str):
        expanded = os.path.expandvars(value)
        return "" if expanded == value and value.startswith("${") and value.endswith("}") else expanded
    if isinstance(value, dict):
        return {k: _expand_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env_vars(item) for item in value]
    return value


def load_config(config_path: str = "config/supabase_config.json") -> Dict:
    """Load configuration from file with env var interpolation."""
    with open(config_path, 'r') as f:
        return _expand_env_vars(json.load(f))


def main():
    parser = argparse.ArgumentParser(description='Migrate Hybrid VCS data to Supabase')
    parser.add_argument('--config', default='config/supabase_config.json', help='Config file path')
    parser.add_argument('--vcs-db', default='./hybrid_repo/state.db', help='VCS SQLite database path')
    parser.add_argument('--spider-db', default='./spider_data.db', help='Spider SQLite database path')
    parser.add_argument('--compliance-db', default='./compliance.db', help='Compliance SQLite database path')
    parser.add_argument('--verify', action='store_true', help='Verify migration after completion')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be migrated without actually migrating')
    
    args = parser.parse_args()
    
    # Load configuration
    config = load_config(args.config)
    supabase_config = config.get('supabase', {})
    
    # Setup paths
    sqlite_paths = {
        'vcs': args.vcs_db,
        'spider': args.spider_db,
        'compliance': args.compliance_db
    }
    
    # Build connection string
    db_conn = supabase_config.get('db_connection', {})
    pg_connection_string = None
    if db_conn.get('host'):
        pg_connection_string = f"postgresql://{db_conn['user']}:{db_conn['password']}@{db_conn['host']}:{db_conn['port']}/{db_conn['database']}"
    
    # Initialize migration manager
    migrator = MigrationManager(
        sqlite_paths=sqlite_paths,
        supabase_url=os.getenv('SUPABASE_URL', supabase_config.get('url')),
        supabase_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY', supabase_config.get('service_role_key')),
        pg_connection_string=pg_connection_string
    )
    
    try:
        if args.dry_run:
            logger.info("DRY RUN - No data will be migrated")
            for db_name, path in sqlite_paths.items():
                if os.path.exists(path):
                    conn = sqlite3.connect(path)
                    cursor = conn.cursor()
                    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                    tables = cursor.fetchall()
                    logger.info(f"{db_name} database tables: {[t[0] for t in tables]}")
                    conn.close()
        else:
            # Run migration
            results = migrator.run_full_migration()
            
            # Save results
            results_file = f"migration_results_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2, default=str)
            logger.info(f"Migration results saved to: {results_file}")
            
            # Verify if requested
            if args.verify:
                verification = migrator.verify_migration()
                logger.info(f"Verification results: {verification}")
                
    except KeyboardInterrupt:
        logger.info("Migration interrupted by user")
    finally:
        migrator.close()


if __name__ == "__main__":
    main()
