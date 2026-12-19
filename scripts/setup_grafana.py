#!/usr/bin/env python3
"""
Grafana Dashboard Setup Script for Hybrid VCS
Configures Grafana with Supabase PostgreSQL data source and imports dashboards
"""

import os
import sys
import json
import argparse
import logging
import shutil
from pathlib import Path
from typing import Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('grafana_setup')


class GrafanaSetup:
    """Setup and configure Grafana for Hybrid VCS monitoring"""
    
    # Default paths - Grafana on Disk D
    DEFAULT_GRAFANA_PATHS = [
        "D:/Grafana",           # Primary path (Disk D)
        "D:/Program Files/Grafana",
        "D:/grafana",
        "C:/Program Files/Grafana",  # Fallback to C drive
        "/usr/share/grafana",    # Linux
        "/opt/grafana",          # Linux alternative
        "/Applications/Grafana.app/Contents/MacOS",  # macOS
    ]
    
    GRAFANA_CONFIG_PATHS = [
        "D:/Grafana/conf/defaults.ini",
        "D:/Grafana/conf/custom.ini",
        "D:/Program Files/Grafana/conf/defaults.ini",
        "C:/Program Files/Grafana/conf/defaults.ini",
        "/etc/grafana/grafana.ini",
        "/usr/local/etc/grafana/grafana.ini",
    ]
    
    DASHBOARD_PROVISIONING_PATHS = [
        "D:/Grafana/conf/provisioning/dashboards",
        "D:/Program Files/Grafana/conf/provisioning/dashboards",
        "C:/Program Files/Grafana/conf/provisioning/dashboards",
        "/etc/grafana/provisioning/dashboards",
        "/usr/local/etc/grafana/provisioning/dashboards",
    ]
    
    DATASOURCE_PROVISIONING_PATHS = [
        "D:/Grafana/conf/provisioning/datasources",
        "D:/Program Files/Grafana/conf/provisioning/datasources",
        "C:/Program Files/Grafana/conf/provisioning/datasources",
        "/etc/grafana/provisioning/datasources",
        "/usr/local/etc/grafana/provisioning/datasources",
    ]
    
    def __init__(self, grafana_path: Optional[str] = None, supabase_config_path: str = "config/supabase_config.json"):
        self.grafana_path = self._find_grafana_path(grafana_path)
        self.supabase_config = self._load_supabase_config(supabase_config_path)
        self.provisioning_path = self._find_provisioning_path()
        
    def _find_grafana_path(self, custom_path: Optional[str]) -> Optional[str]:
        """Find Grafana installation path"""
        if custom_path and os.path.exists(custom_path):
            logger.info(f"Using custom Grafana path: {custom_path}")
            return custom_path
            
        for path in self.DEFAULT_GRAFANA_PATHS:
            if os.path.exists(path):
                logger.info(f"Found Grafana at: {path}")
                return path
                
        logger.error("Grafana installation not found. Please specify path with --grafana-path")
        return None
    
    def _expand_env_vars(self, value):
        """Recursively expand ${VAR} placeholders in loaded JSON config."""
        if isinstance(value, str):
            expanded = os.path.expandvars(value)
            return "" if expanded == value and value.startswith("${") and value.endswith("}") else expanded
        if isinstance(value, dict):
            return {k: self._expand_env_vars(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self._expand_env_vars(item) for item in value]
        return value

    def _load_supabase_config(self, config_path: str) -> Dict:
        """Load Supabase configuration with env var interpolation."""
        try:
            with open(config_path, 'r') as f:
                return self._expand_env_vars(json.load(f))
        except Exception as e:
            logger.error(f"Failed to load Supabase config: {e}")
            return {}
    
    def _find_provisioning_path(self) -> Optional[str]:
        """Find Grafana provisioning directory"""
        for path in self.DASHBOARD_PROVISIONING_PATHS:
            if os.path.exists(os.path.dirname(path)):
                return os.path.dirname(path)
        return None
    
    def create_datasource_provisioning(self) -> bool:
        """Create datasource provisioning configuration for Supabase"""
        if not self.provisioning_path:
            logger.error("Grafana provisioning path not found")
            return False
        
        datasource_dir = os.path.join(self.provisioning_path, "datasources")
        os.makedirs(datasource_dir, exist_ok=True)
        
        # Get database connection details
        db_config = self.supabase_config.get('supabase', {}).get('db_connection', {})
        
        datasource_config = {
            "apiVersion": 1,
            "datasources": [
                {
                    "name": "Supabase PostgreSQL",
                    "type": "postgres",
                    "access": "proxy",
                    "url": f"{db_config.get('host', 'localhost')}:{db_config.get('port', 5432)}",
                    "database": db_config.get('database', 'postgres'),
                    "user": db_config.get('user', 'postgres'),
                    "secureJsonData": {
                        "password": db_config.get('password', '')
                    },
                    "jsonData": {
                        "sslmode": db_config.get('ssl_mode', 'require'),
                        "maxOpenConns": 100,
                        "maxIdleConns": 100,
                        "maxIdleConnsAuto": True,
                        "connMaxLifetime": 14400,
                        "postgresVersion": 1400,
                        "timescaledb": False
                    },
                    "editable": True
                }
            ]
        }
        
        config_path = os.path.join(datasource_dir, "supabase.yaml")
        try:
            with open(config_path, 'w') as f:
                json.dump(datasource_config, f, indent=2)
            logger.info(f"Created datasource provisioning: {config_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to create datasource provisioning: {e}")
            return False
    
    def create_dashboard_provisioning(self) -> bool:
        """Create dashboard provisioning configuration"""
        if not self.provisioning_path:
            logger.error("Grafana provisioning path not found")
            return False
        
        dashboard_dir = os.path.join(self.provisioning_path, "dashboards")
        os.makedirs(dashboard_dir, exist_ok=True)
        
        # Create dashboard directory for Hybrid VCS
        hybrid_vcs_dashboard_dir = os.path.join(dashboard_dir, "hybrid-vcs")
        os.makedirs(hybrid_vcs_dashboard_dir, exist_ok=True)
        
        # Copy dashboard JSON file
        source_dashboard = "monitoring/grafana_dashboard.json"
        if os.path.exists(source_dashboard):
            dest_dashboard = os.path.join(hybrid_vcs_dashboard_dir, "hybrid_vcs_dashboard.json")
            try:
                shutil.copy2(source_dashboard, dest_dashboard)
                logger.info(f"Copied dashboard to: {dest_dashboard}")
            except Exception as e:
                logger.error(f"Failed to copy dashboard: {e}")
                return False
        else:
            logger.warning(f"Source dashboard not found: {source_dashboard}")
        
        # Create provisioning configuration
        provisioning_config = {
            "apiVersion": 1,
            "providers": [
                {
                    "name": "Hybrid VCS Dashboards",
                    "orgId": 1,
                    "folder": "Hybrid VCS",
                    "type": "file",
                    "disableDeletion": False,
                    "updateIntervalSeconds": 30,
                    "allowUiUpdates": True,
                    "options": {
                        "path": hybrid_vcs_dashboard_dir
                    }
                }
            ]
        }
        
        config_path = os.path.join(dashboard_dir, "hybrid-vcs.yaml")
        try:
            with open(config_path, 'w') as f:
                json.dump(provisioning_config, f, indent=2)
            logger.info(f"Created dashboard provisioning: {config_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to create dashboard provisioning: {e}")
            return False
    
    def update_grafana_config(self) -> bool:
        """Update Grafana configuration for optimal performance"""
        # Find grafana.ini
        grafana_ini = None
        for path in self.GRAFANA_CONFIG_PATHS:
            if os.path.exists(path):
                grafana_ini = path
                break
        
        if not grafana_ini:
            logger.warning("grafana.ini not found, skipping config update")
            return False
        
        logger.info(f"Updating Grafana config: {grafana_ini}")
        
        # Read current config
        try:
            with open(grafana_ini, 'r') as f:
                config_lines = f.readlines()
        except Exception as e:
            logger.error(f"Failed to read grafana.ini: {e}")
            return False
        
        # Settings to add/update
        settings_to_add = [
            "\n# Hybrid VCS Database Project Settings\n",
            "[database]\n",
            "type = sqlite3\n",
            "path = grafana.db\n",
            "\n[analytics]\n",
            "reporting_enabled = false\n",
            "check_for_updates = true\n",
            "\n[security]\n",
            "admin_user = admin\n",
            "admin_password = admin\n",
            "allow_embedding = true\n",
            "\n[users]\n",
            "allow_sign_up = false\n",
            "allow_org_create = false\n",
            "auto_assign_org = true\n",
            "auto_assign_org_role = Viewer\n",
            "\n[auth.anonymous]\n",
            "enabled = true\n",
            "org_name = Main Org.\n",
            "org_role = Viewer\n",
            "\n[feature_toggles]\n",
            "publicDashboards = true\n",
            "\n[unified_alerting]\n",
            "enabled = true\n",
            "\n[log]\n",
            "mode = console file\n",
            "level = info\n",
        ]
        
        # Check if Hybrid VCS settings already exist
        config_text = ''.join(config_lines)
        if "Hybrid VCS Database Project Settings" in config_text:
            logger.info("Hybrid VCS settings already present in grafana.ini")
            return True
        
        # Append settings
        try:
            with open(grafana_ini, 'a') as f:
                f.writelines(settings_to_add)
            logger.info("Updated grafana.ini with Hybrid VCS settings")
            return True
        except Exception as e:
            logger.error(f"Failed to update grafana.ini: {e}")
            return False
    
    def create_environment_file(self) -> bool:
        """Create environment file for Grafana on Windows (Disk D)"""
        if not self.grafana_path:
            return False
        
        env_content = f"""# Grafana Environment Configuration for Hybrid VCS
# Grafana installed on Disk D

GF_PATHS_DATA=D:/Grafana/data
GF_PATHS_LOGS=D:/Grafana/logs
GF_PATHS_PLUGINS=D:/Grafana/plugins
GF_PATHS_PROVISIONING=D:/Grafana/conf/provisioning

# Server configuration
GF_SERVER_HTTP_PORT=3000
GF_SERVER_DOMAIN=localhost
GF_SERVER_ROOT_URL=http://localhost:3000/

# Database (using SQLite on Disk D)
GF_DATABASE_TYPE=sqlite3
GF_DATABASE_PATH=D:/Grafana/data/grafana.db

# Security
GF_SECURITY_ADMIN_USER=admin
GF_SECURITY_ADMIN_PASSWORD=admin
GF_SECURITY_ALLOW_EMBEDDING=true

# Analytics
GF_ANALYTICS_REPORTING_ENABLED=false
GF_ANALYTICS_CHECK_FOR_UPDATES=true

# Users
GF_USERS_ALLOW_SIGN_UP=false
GF_USERS_ALLOW_ORG_CREATE=false
GF_USERS_AUTO_ASSIGN_ORG=true
GF_USERS_AUTO_ASSIGN_ORG_ROLE=Viewer

# Anonymous access
GF_AUTH_ANONYMOUS_ENABLED=true
GF_AUTH_ANONYMOUS_ORG_NAME=Main Org.
GF_AUTH_ANONYMOUS_ORG_ROLE=Viewer

# Logging
GF_LOG_MODE=console file
GF_LOG_LEVEL=info
"""
        
        env_path = os.path.join(self.grafana_path, "grafana.env")
        try:
            with open(env_path, 'w') as f:
                f.write(env_content)
            logger.info(f"Created environment file: {env_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to create environment file: {e}")
            return False
    
    def create_startup_script(self) -> bool:
        """Create startup script for Grafana with Disk D configuration"""
        if not self.grafana_path:
            return False
        
        # Windows batch script
        bat_script = f"""@echo off
REM Grafana Startup Script for Hybrid VCS
REM Grafana located on Disk D

set GF_PATHS_DATA=D:\\Grafana\\data
set GF_PATHS_LOGS=D:\\Grafana\\logs
set GF_PATHS_PLUGINS=D:\\Grafana\\plugins
set GF_PATHS_PROVISIONING=D:\\Grafana\\conf\\provisioning

set GF_SERVER_HTTP_PORT=3000
set GF_SERVER_DOMAIN=localhost

set GF_SECURITY_ADMIN_USER=admin
set GF_SECURITY_ADMIN_PASSWORD=admin

set GF_DATABASE_TYPE=sqlite3
set GF_DATABASE_PATH=D:\\Grafana\\data\\grafana.db

echo Starting Grafana with Hybrid VCS configuration...
echo Data directory: %GF_PATHS_DATA%
echo Logs directory: %GF_PATHS_LOGS%

if not exist "%GF_PATHS_DATA%" mkdir "%GF_PATHS_DATA%"
if not exist "%GF_PATHS_LOGS%" mkdir "%GF_PATHS_LOGS%"
if not exist "%GF_PATHS_PLUGINS%" mkdir "%GF_PATHS_PLUGINS%"
if not exist "%GF_PATHS_PROVISIONING%" mkdir "%GF_PATHS_PROVISIONING%"

start "Grafana" "{self.grafana_path}\\bin\\grafana-server.exe" -homepath "{self.grafana_path}"
echo Grafana started at http://localhost:3000
echo Default credentials: admin / admin
"""
        
        bat_path = os.path.join(self.grafana_path, "start_grafana.bat")
        try:
            with open(bat_path, 'w') as f:
                f.write(bat_script)
            logger.info(f"Created Windows startup script: {bat_path}")
        except Exception as e:
            logger.error(f"Failed to create Windows startup script: {e}")
        
        # PowerShell script
        ps_script = f"""# Grafana Startup Script for Hybrid VCS
# Grafana located on Disk D

$env:GF_PATHS_DATA = "D:\\Grafana\\data"
$env:GF_PATHS_LOGS = "D:\\Grafana\\logs"
$env:GF_PATHS_PLUGINS = "D:\\Grafana\\plugins"
$env:GF_PATHS_PROVISIONING = "D:\\Grafana\\conf\\provisioning"

$env:GF_SERVER_HTTP_PORT = "3000"
$env:GF_SERVER_DOMAIN = "localhost"

$env:GF_SECURITY_ADMIN_USER = "admin"
$env:GF_SECURITY_ADMIN_PASSWORD = "admin"

$env:GF_DATABASE_TYPE = "sqlite3"
$env:GF_DATABASE_PATH = "D:\\Grafana\\data\\grafana.db"

# Create directories if they don't exist
@("data", "logs", "plugins", "conf\\provisioning\\dashboards", "conf\\provisioning\\datasources") | ForEach-Object {{
    $path = Join-Path "D:\\Grafana" $_
    if (!(Test-Path $path)) {{
        New-Item -ItemType Directory -Path $path -Force
        Write-Host "Created directory: $path"
    }}
}}

Write-Host "Starting Grafana with Hybrid VCS configuration..."
Write-Host "Data directory: $($env:GF_PATHS_DATA)"
Write-Host "Logs directory: $($env:GF_PATHS_LOGS)"

$grafanaExe = Join-Path "{self.grafana_path}" "bin\\grafana-server.exe"
$homepath = "{self.grafana_path}"

Start-Process -FilePath $grafanaExe -ArgumentList "-homepath", $homepath -WindowStyle Normal

Write-Host "Grafana started at http://localhost:3000"
Write-Host "Default credentials: admin / admin"
Write-Host "Press any key to continue..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
"""
        
        ps_path = os.path.join(self.grafana_path, "start_grafana.ps1")
        try:
            with open(ps_path, 'w') as f:
                f.write(ps_script)
            logger.info(f"Created PowerShell startup script: {ps_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to create PowerShell startup script: {e}")
            return False
    
    def setup_all(self) -> bool:
        """Run complete Grafana setup"""
        logger.info("Starting Grafana setup for Hybrid VCS...")
        
        if not self.grafana_path:
            logger.error("Grafana not found. Setup cannot continue.")
            return False
        
        success = True
        
        # Create necessary directories
        for subdir in ["data", "logs", "plugins", "conf/provisioning/dashboards", "conf/provisioning/datasources"]:
            path = os.path.join(self.grafana_path, subdir)
            try:
                os.makedirs(path, exist_ok=True)
                logger.info(f"Created directory: {path}")
            except Exception as e:
                logger.error(f"Failed to create directory {path}: {e}")
                success = False
        
        # Setup components
        if not self.create_datasource_provisioning():
            success = False
        
        if not self.create_dashboard_provisioning():
            success = False
        
        if not self.update_grafana_config():
            success = False
        
        if not self.create_environment_file():
            success = False
        
        if not self.create_startup_script():
            success = False
        
        if success:
            logger.info("=" * 60)
            logger.info("Grafana setup completed successfully!")
            logger.info("=" * 60)
            logger.info(f"Grafana path: {self.grafana_path}")
            logger.info("To start Grafana:")
            logger.info(f"  1. Run: {self.grafana_path}\\start_grafana.bat")
            logger.info(f"  2. Or run: {self.grafana_path}\\start_grafana.ps1")
            logger.info("  3. Open: http://localhost:3000")
            logger.info("  4. Login: admin / admin")
            logger.info("=" * 60)
        else:
            logger.warning("Grafana setup completed with some errors")
        
        return success


def main():
    parser = argparse.ArgumentParser(description='Setup Grafana for Hybrid VCS Database Project')
    parser.add_argument('--grafana-path', help='Path to Grafana installation (default: auto-detect)')
    parser.add_argument('--supabase-config', default='config/supabase_config.json',
                       help='Path to Supabase configuration file')
    parser.add_argument('--check-only', action='store_true',
                       help='Only check Grafana installation without modifying')
    
    args = parser.parse_args()
    
    if args.check_only:
        setup = GrafanaSetup(args.grafana_path, args.supabase_config)
        if setup.grafana_path:
            print(f"✅ Grafana found at: {setup.grafana_path}")
            print(f"   Provisioning path: {setup.provisioning_path or 'Not found'}")
            sys.exit(0)
        else:
            print("❌ Grafana not found")
            sys.exit(1)
    
    setup = GrafanaSetup(args.grafana_path, args.supabase_config)
    success = setup.setup_all()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
