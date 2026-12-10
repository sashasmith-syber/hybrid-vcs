#!/usr/bin/env python3
"""
Development server runner for Hybrid VCS.
Loads environment variables and starts the server with debug/hot reload.
"""

import os
import sys
import logging
from pathlib import Path

# Windows consoles default to cp1252; startup output uses emoji
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from hybrid_vcs import create_server

def load_env_file():
    """Load .env file if it exists."""
    env_file = project_root / ".env"
    if env_file.exists():
        print("Loading .env file...")
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()
                    print(f"  {key.strip()} = {value.strip()}")
    else:
        print("No .env file found, using defaults")

def main():
    """Start the development server."""
    print("Starting Hybrid VCS Development Server")
    print("=" * 50)

    # Load environment variables
    load_env_file()

    # Configure from environment
    host = os.getenv('HYBRID_VCS_HOST', 'localhost')
    port = int(os.getenv('HYBRID_VCS_PORT', '8081'))
    debug = os.getenv('HYBRID_VCS_DEBUG', 'true').lower() == 'true'

    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Debug mode: {debug}")
    print()

    # Configure logging
    log_level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    try:
        # Create and start the server
        server = create_server(host=host, port=port)
        server.start()

        print("Server started successfully!")
        print(f"API available at: http://{host}:{port}")
        print()
        print("Available endpoints:")
        print("  GET  /health                    - Server health check")
        print("  GET  /api/history              - Get content history")
        print("  POST /api/save-page            - Save webpage content")
        print("  POST /api/save-selection       - Save text selection")
        print("  POST /api/save-link            - Save link data")
        print("  GET  /api/versions/{commit}    - Get version details")
        print()
        print("Ready for Comet Browser extension connections!")
        print("Server will restart automatically on code changes")
        print("Press Ctrl+C to stop")

        # Keep running until interrupted
        import time
        try:
            while server.is_running():
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nShutdown requested...")

    except Exception as e:
        print(f"Failed to start server: {e}")
        if debug:
            import traceback
            traceback.print_exc()
        return 1

    finally:
        if 'server' in locals():
            print("Stopping server...")
            server.stop()
            print("Server stopped")

    return 0

if __name__ == "__main__":
    sys.exit(main())