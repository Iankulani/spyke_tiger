#!/usr/bin/env python3
"""
Spyke Tiger Guard - Process Monitor and Auto-restart
"""
import os
import sys
import time
import signal
import subprocess
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('guard.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("SpykeGuard")

class SpykeGuard:
    def __init__(self, script_path="spyke_tiger.py"):
        self.script_path = script_path
        self.process = None
        self.running = True
        
    def start(self):
        """Start Spyke Tiger process"""
        try:
            self.process = subprocess.Popen(
                [sys.executable, self.script_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            logger.info(f"Started Spyke Tiger (PID: {self.process.pid})")
            return True
        except Exception as e:
            logger.error(f"Failed to start: {e}")
            return False
    
    def monitor(self):
        """Monitor and auto-restart on failure"""
        while self.running:
            if self.process:
                ret = self.process.poll()
                if ret is not None:
                    logger.warning(f"Process exited with code {ret}, restarting...")
                    self.start()
            time.sleep(5)
    
    def stop(self):
        """Stop the process"""
        self.running = False
        if self.process:
            self.process.terminate()
            time.sleep(2)
            if self.process.poll() is None:
                self.process.kill()
            logger.info("Spyke Tiger stopped")

if __name__ == "__main__":
    guard = SpykeGuard()
    guard.start()
    
    try:
        guard.monitor()
    except KeyboardInterrupt:
        guard.stop()
        logger.info("Guard stopped")