#!/usr/bin/env python3
"""
Quick Start Script for Hybrid VCS Database Project
Automates the setup process for Supabase + Grafana integration
"""

import os
import sys
import subprocess
import json
import time
import argparse
from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('quickstart')


class DatabaseProjectQuickstart:
    """Automated setup for Hybrid VCS Database Project"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.checks = {}
        
    def check_prerequisites(self) -> bool:
        """Check if all prerequisites are met"""
        logger.info("Checking prerequisites...")
        
        # Check Python version
        python_version = sys.version_info
        self.checks['python'] = python_version >= (3, 8)
        logger.info(f"Python {python_version.major}.{python_version.minor}: {'✅' if self.checks['python'] else '❌'}")
        
        # Check Docker
        try:
            result = subprocess.run(['docker', '--version'], capture_output=True, text=True)
            self.checks['docker'] = result.returncode == 0
            logger.info(f"Docker: {'✅' if self.checks['docker'] else '❌'}")
        except:
            self.checks['docker'] = False
            logger.info("Docker: ❌ (not found)")
        
        # Check Docker Compose
        try:
            result = subprocess.run(['docker-compose', '--version'], capture_output=True, text=True)
            self.checks['docker_compose'] = result.returncode == 0
            logger.info(f"Docker Compose: {'✅' if self.checks['docker_compose'] else '❌'}")
        except:
            self.checks['docker_compose'] = False
            logger.info("Docker Compose: ❌ (not found)")
        
        # Check if required files exist
        required_files = [
            'config/supabase_config.json',
            'database/supabase_schema.sql',
            'docker-compose.supabase.yml',
            'monitoring/grafana_dashboard.json'
        ]
        
        for file in required_files:
            path = self.project_root / file
            exists = path.exists()
            self.checks[f'file_{file}'] = exists
            status = '✅' if exists else '❌'
            logger.info(f"File {file}: {status}")
        
        all_good = all(self.checks.values())
        if not all_good:
            logger.warning("Some prerequisites are missing!")
        
        return all_good
    
    def install_dependencies(self) -> bool:
        """Install Python dependencies"""
        logger.info("Installing Python dependencies...")
        
        try:
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'],
                cwd=self.project_root,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("✅ Dependencies installed successfully")
                return True
            else:
                logger.error(f"❌ Failed to install dependencies: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error installing dependencies: {e}")
            return False
    
    def start_supabase_stack(self) -> bool:
        """Start the local Supabase stack with Docker Compose"""
        logger.info("Starting Supabase stack...")
        
        try:
            # Start services
            result = subprocess.run(
                ['docker-compose', '-f', 'docker-compose.supabase.yml', 'up', '-d'],
                cwd=self.project_root,
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                logger.info("✅ Supabase stack started")
                logger.info("Services will be available at:")
                logger.info("  - Supabase Studio: http://localhost:54323")
                logger.info("  - Supabase REST API: http://localhost:54321")
                logger.info("  - Grafana: http://localhost:3000 (admin/admin)")
                logger.info("  - Prometheus: http://localhost:9090")
                return True
            else:
                logger.error(f"❌ Failed to start Supabase stack: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error starting Supabase stack: {e}")
            return False
    
    def wait_for_services(self, timeout: int = 120) -> bool:
        """Wait for services to be ready"""
        logger.info(f"Waiting for services to be ready (timeout: {timeout}s)...")
        
        services = {
            'Supabase REST API': 'http://localhost:54321/health',
            'Grafana': 'http://localhost:3000/api/health',
            'Prometheus': 'http://localhost:9090/-/healthy'
        }
        
        import urllib.request
        import urllib.error
        
        start_time = time.time()
        ready_services = set()
        
