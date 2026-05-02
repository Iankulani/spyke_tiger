#!/usr/bin/env python3
"""
🐅 SPYKE TIGER - Advanced Cybersecurity Command Center
Author: Ian Carter Kulani
Version: 2.3.1

A comprehensive security tool with multi-platform command execution:
- Web-based command interface
- Discord bot integration
- Telegram bot integration  
- Slack bot integration
- WhatsApp bot integration
- SSH command execution on remote servers
- Network scanning and traffic generation
- Security monitoring and threat detection
"""

import os
import sys
import json
import time
import socket
import threading
import subprocess
import requests
import logging
import platform
import psutil
import hashlib
import sqlite3
import ipaddress
import re
import random
import datetime
import signal
import base64
import urllib.parse
import uuid
import struct
import shutil
import asyncio
from pathlib import Path
from typing import Dict, List, Set, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from concurrent.futures import ThreadPoolExecutor
from cryptography.fernet import Fernet
from http.server import HTTPServer, BaseHTTPRequestHandler
import json as json_module

# Web server for command interface
from flask import Flask, render_template_string, request, jsonify, session
from flask_socketio import SocketIO, emit
import secrets

# Optional imports with fallbacks
try:
    import discord
    from discord.ext import commands
    DISCORD_AVAILABLE = True
except ImportError:
    DISCORD_AVAILABLE = False

try:
    from telethon import TelegramClient, events
    TELETHON_AVAILABLE = True
except ImportError:
    TELETHON_AVAILABLE = False

try:
    from slack_sdk import WebClient
    SLACK_AVAILABLE = True
except ImportError:
    SLACK_AVAILABLE = False

try:
    import paramiko
    PARAMIKO_AVAILABLE = True
except ImportError:
    PARAMIKO_AVAILABLE = False

# =====================
# SPYKE TIGER THEME COLORS
# =====================
class SpykeTheme:
    """Red/Orange theme for Spyke Tiger"""
    RED = '\033[38;5;196m'
    ORANGE = '\033[38;5;208m'
    DARK_RED = '\033[38;5;124m'
    BRIGHT_ORANGE = '\033[38;5;214m'
    GOLD = '\033[38;5;220m'
    WHITE = '\033[38;5;255m'
    GRAY = '\033[38;5;245m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

Colors = SpykeTheme

# =====================
# CONFIGURATION
# =====================
CONFIG_DIR = ".spyke_tiger"
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
DISCORD_CONFIG_FILE = os.path.join(CONFIG_DIR, "discord_config.json")
TELEGRAM_CONFIG_FILE = os.path.join(CONFIG_DIR, "telegram_config.json")
SLACK_CONFIG_FILE = os.path.join(CONFIG_DIR, "slack_config.json")
WHATSAPP_CONFIG_FILE = os.path.join(CONFIG_DIR, "whatsapp_config.json")
DATABASE_FILE = os.path.join(CONFIG_DIR, "spyke_data.db")
LOG_FILE = os.path.join(CONFIG_DIR, "spyke_tiger.log")
SSH_CONFIG_FILE = os.path.join(CONFIG_DIR, "ssh_config.json")
REPORT_DIR = "reports"
SCAN_DIR = "scans"

for directory in [CONFIG_DIR, REPORT_DIR, SCAN_DIR]:
    Path(directory).mkdir(exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("SpykeTiger")

# =====================
# DATABASE MANAGER
# =====================
class DatabaseManager:
    def __init__(self, db_path: str = DATABASE_FILE):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.init_tables()
    
    def init_tables(self):
        tables = [
            """
            CREATE TABLE IF NOT EXISTS command_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                command TEXT NOT NULL,
                source TEXT DEFAULT 'web',
                success BOOLEAN DEFAULT 1,
                output TEXT,
                execution_time REAL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS threats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                threat_type TEXT NOT NULL,
                source_ip TEXT NOT NULL,
                severity TEXT NOT NULL,
                description TEXT,
                resolved BOOLEAN DEFAULT 0
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS scans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                target TEXT NOT NULL,
                scan_type TEXT NOT NULL,
                results TEXT,
                execution_time REAL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS ssh_servers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                host TEXT NOT NULL,
                port INTEGER DEFAULT 22,
                username TEXT NOT NULL,
                password TEXT,
                key_file TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'disconnected'
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS platform_status (
                platform TEXT PRIMARY KEY,
                enabled BOOLEAN DEFAULT 0,
                last_connected DATETIME,
                status TEXT
            )
            """
        ]
        
        for table_sql in tables:
            try:
                self.conn.execute(table_sql)
            except Exception as e:
                logger.error(f"Table creation error: {e}")
        
        self.conn.commit()
    
    def log_command(self, command: str, source: str, success: bool, 
                   output: str = "", execution_time: float = 0.0):
        try:
            self.conn.execute('''
                INSERT INTO command_history (command, source, success, output, execution_time)
                VALUES (?, ?, ?, ?, ?)
            ''', (command, source, success, output[:5000], execution_time))
            self.conn.commit()
        except Exception as e:
            logger.error(f"Failed to log command: {e}")
    
    def get_command_history(self, limit: int = 50) -> List[Dict]:
        try:
            cursor = self.conn.execute('''
                SELECT * FROM command_history ORDER BY timestamp DESC LIMIT ?
            ''', (limit,))
            return [dict(row) for row in cursor.fetchall()]
        except Exception as e:
            logger.error(f"Failed to get history: {e}")
            return []
    
    def log_scan(self, target: str, scan_type: str, results: str, execution_time: float):
        try:
            self.conn.execute('''
                INSERT INTO scans (target, scan_type, results, execution_time)
                VALUES (?, ?, ?, ?)
            ''', (target, scan_type, results[:10000], execution_time))
            self.conn.commit()
        except Exception as e:
            logger.error(f"Failed to log scan: {e}")
    
    def get_stats(self) -> Dict:
        stats = {}
        try:
            cursor = self.conn.execute('SELECT COUNT(*) FROM command_history')
            stats['total_commands'] = cursor.fetchone()[0]
            
            cursor = self.conn.execute('SELECT COUNT(*) FROM threats WHERE resolved = 0')
            stats['active_threats'] = cursor.fetchone()[0]
            
            cursor = self.conn.execute('SELECT COUNT(*) FROM scans')
            stats['total_scans'] = cursor.fetchone()[0]
            
            cursor = self.conn.execute('SELECT COUNT(*) FROM ssh_servers')
            stats['ssh_servers'] = cursor.fetchone()[0]
        except:
            stats = {'total_commands': 0, 'active_threats': 0, 'total_scans': 0, 'ssh_servers': 0}
        
        return stats
    
    def close(self):
        if self.conn:
            self.conn.close()

# =====================
# SSH MANAGER
# =====================
class SSHManager:
    def __init__(self, db: DatabaseManager):
        self.db = db
        self.connections = {}
        self.lock = threading.Lock()
    
    def add_server(self, name: str, host: str, username: str, 
                   password: str = None, port: int = 22) -> Dict:
        server_id = str(uuid.uuid4())[:8]
        try:
            self.db.conn.execute('''
                INSERT INTO ssh_servers (id, name, host, port, username, password)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (server_id, name, host, port, username, password))
            self.db.conn.commit()
            return {'success': True, 'server_id': server_id, 'message': f'Server {name} added'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def list_servers(self) -> List[Dict]:
        cursor = self.db.conn.execute('SELECT * FROM ssh_servers ORDER BY name')
        return [dict(row) for row in cursor.fetchall()]
    
    def connect(self, server_id: str) -> Dict:
        if not PARAMIKO_AVAILABLE:
            return {'success': False, 'error': 'paramiko not installed'}
        
        with self.lock:
            if server_id in self.connections:
                return {'success': True, 'message': 'Already connected'}
            
            cursor = self.db.conn.execute('SELECT * FROM ssh_servers WHERE id = ?', (server_id,))
            server = cursor.fetchone()
            
            if not server:
                return {'success': False, 'error': 'Server not found'}
            
            try:
                client = paramiko.SSHClient()
                client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                
                connect_kwargs = {
                    'hostname': server['host'],
                    'port': server['port'],
                    'username': server['username'],
                    'timeout': 30
                }
                
                if server['password']:
                    connect_kwargs['password'] = server['password']
                else:
                    return {'success': False, 'error': 'No authentication method'}
                
                client.connect(**connect_kwargs)
                self.connections[server_id] = client
                
                self.db.conn.execute('UPDATE ssh_servers SET status = ? WHERE id = ?', 
                                    ('connected', server_id))
                self.db.conn.commit()
                
                return {'success': True, 'message': f'Connected to {server["name"]}'}
                
            except Exception as e:
                return {'success': False, 'error': str(e)}
    
    def execute(self, server_id: str, command: str) -> Dict:
        if server_id not in self.connections:
            connect_result = self.connect(server_id)
            if not connect_result['success']:
                return connect_result
        
        client = self.connections[server_id]
        
        try:
            stdin, stdout, stderr = client.exec_command(command, timeout=30)
            output = stdout.read().decode('utf-8', errors='ignore')
            error = stderr.read().decode('utf-8', errors='ignore')
            
            return {
                'success': len(error) == 0,
                'output': output if output else error,
                'command': command
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def disconnect(self, server_id: str = None):
        with self.lock:
            if server_id:
                if server_id in self.connections:
                    try:
                        self.connections[server_id].close()
                    except:
                        pass
                    del self.connections[server_id]
                    self.db.conn.execute('UPDATE ssh_servers SET status = ? WHERE id = ?',
                                        ('disconnected', server_id))
                    self.db.conn.commit()
            else:
                for sid in list(self.connections.keys()):
                    try:
                        self.connections[sid].close()
                    except:
                        pass
                    del self.connections[sid]
                self.db.conn.execute('UPDATE ssh_servers SET status = ?', ('disconnected',))
                self.db.conn.commit()

# =====================
# NETWORK TOOLS
# =====================
class NetworkTools:
    @staticmethod
    def ping(target: str, count: int = 4) -> Dict:
        try:
            if platform.system().lower() == 'windows':
                cmd = ['ping', '-n', str(count), target]
            else:
                cmd = ['ping', '-c', str(count), target]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return {
                'success': result.returncode == 0,
                'output': result.stdout if result.stdout else result.stderr
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def scan_ports(target: str, ports: str = "1-1000") -> Dict:
        try:
            if shutil.which('nmap'):
                cmd = ['nmap', '-T4', '-F', target]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
                return {'success': True, 'output': result.stdout}
            else:
                # Simple port scan without nmap
                open_ports = []
                start_port, end_port = 1, 1000
                if '-' in ports:
                    start_port, end_port = map(int, ports.split('-'))
                
                for port in range(start_port, min(end_port + 1, 1000)):
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(0.5)
                    result = sock.connect_ex((target, port))
                    if result == 0:
                        open_ports.append(port)
                    sock.close()
                
                return {
                    'success': True,
                    'output': f"Open ports: {open_ports}" if open_ports else "No open ports found"
                }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def traceroute(target: str) -> Dict:
        try:
            if platform.system().lower() == 'windows':
                cmd = ['tracert', '-d', '-h', '30', target]
            else:
                cmd = ['traceroute', '-n', '-m', '30', target]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            return {'success': True, 'output': result.stdout}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def dns_lookup(domain: str) -> Dict:
        try:
            cmd = ['dig', domain, '+short']
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                # Fallback to nslookup
                cmd = ['nslookup', domain]
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            return {'success': True, 'output': result.stdout}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def whois(domain: str) -> Dict:
        try:
            cmd = ['whois', domain]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            output = result.stdout[:5000]  # Limit output size
            return {'success': True, 'output': output}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def get_ip_location(ip: str) -> Dict:
        try:
            response = requests.get(f"http://ip-api.com/json/{ip}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == 'success':
                    return {
                        'success': True,
                        'location': f"{data.get('city', 'N/A')}, {data.get('regionName', 'N/A')}, {data.get('country', 'N/A')}",
                        'isp': data.get('isp', 'N/A'),
                        'lat': data.get('lat', 'N/A'),
                        'lon': data.get('lon', 'N/A')
                    }
            return {'success': False, 'error': 'Location lookup failed'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    @staticmethod
    def system_info() -> Dict:
        return {
            'hostname': socket.gethostname(),
            'system': platform.system(),
            'release': platform.release(),
            'cpu_count': psutil.cpu_count(),
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent
        }

# =====================
# DISCORD BOT
# =====================
class DiscordBot:
    def __init__(self, command_handler, db: DatabaseManager):
        self.handler = command_handler
        self.db = db
        self.config = self.load_config()
        self.bot = None
        self.running = False
    
    def load_config(self) -> Dict:
        try:
            if os.path.exists(DISCORD_CONFIG_FILE):
                with open(DISCORD_CONFIG_FILE, 'r') as f:
                    return json.load(f)
        except:
            pass
        return {"enabled": False, "token": "", "prefix": "!"}
    
    def save_config(self, token: str, enabled: bool = True, prefix: str = "!") -> bool:
        try:
            config = {"token": token, "enabled": enabled, "prefix": prefix}
            with open(DISCORD_CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=4)
            self.config = config
            return True
        except Exception as e:
            logger.error(f"Failed to save Discord config: {e}")
            return False
    
    async def start(self):
        if not DISCORD_AVAILABLE:
            logger.error("Discord.py not installed")
            return False
        
        if not self.config.get('token'):
            logger.error("Discord token not configured")
            return False
        
        try:
            intents = discord.Intents.default()
            intents.message_content = True
            
            self.bot = commands.Bot(command_prefix=self.config.get('prefix', '!'), 
                                   intents=intents, help_command=None)
            
            @self.bot.event
            async def on_ready():
                logger.info(f'Discord bot logged in as {self.bot.user}')
                print(f'{Colors.ORANGE}✅ Discord bot connected as {self.bot.user}{Colors.RESET}')
                await self.bot.change_presence(
                    activity=discord.Activity(
                        type=discord.ActivityType.watching,
                        name="Spyke Tiger Commands | !help"
                    )
                )
            
            @self.bot.command(name='ping')
            async def ping_cmd(ctx, target: str = None):
                if target:
                    result = self.handler.execute(f"ping {target}", "discord")
                else:
                    result = self.handler.execute("ping 8.8.8.8", "discord")
                await ctx.send(f"🏓 {result.get('output', 'Pong!')[:500]}")
            
            @self.bot.command(name='scan')
            async def scan_cmd(ctx, target: str, ports: str = None):
                await ctx.send(f"🔍 Scanning {target}...")
                cmd = f"scan {target}"
                if ports:
                    cmd += f" {ports}"
                result = self.handler.execute(cmd, "discord")
                await ctx.send(f"```{result.get('output', 'Scan complete')[:1900]}```")
            
            @self.bot.command(name='traceroute')
            async def traceroute_cmd(ctx, target: str):
                await ctx.send(f"🛣️ Tracing route to {target}...")
                result = self.handler.execute(f"traceroute {target}", "discord")
                await ctx.send(f"```{result.get('output', '')[:1900]}```")
            
            @self.bot.command(name='dns')
            async def dns_cmd(ctx, domain: str):
                result = self.handler.execute(f"dns {domain}", "discord")
                await ctx.send(f"```{result.get('output', '')[:500]}```")
            
            @self.bot.command(name='whois')
            async def whois_cmd(ctx, domain: str):
                await ctx.send(f"🔎 Looking up {domain}...")
                result = self.handler.execute(f"whois {domain}", "discord")
                await ctx.send(f"```{result.get('output', '')[:1900]}```")
            
            @self.bot.command(name='location')
            async def location_cmd(ctx, ip: str):
                result = self.handler.execute(f"location {ip}", "discord")
                if result.get('success'):
                    data = result.get('data', {})
                    await ctx.send(f"📍 **Location for {ip}**\n{data.get('location', 'Unknown')}\nISP: {data.get('isp', 'Unknown')}")
                else:
                    await ctx.send(f"❌ {result.get('output', 'Location lookup failed')}")
            
            @self.bot.command(name='status')
            async def status_cmd(ctx):
                result = self.handler.execute("status", "discord")
                await ctx.send(f"```{result.get('output', '')[:1000]}```")
            
            @self.bot.command(name='help')
            async def help_cmd(ctx):
                help_text = """
**🐅 SPYKE TIGER - Discord Commands**

**Network Commands:**
`!ping <target>` - Ping a target
`!scan <target> [ports]` - Port scan
`!traceroute <target>` - Trace network route
`!dns <domain>` - DNS lookup
`!whois <domain>` - WHOIS lookup
`!location <ip>` - IP geolocation

**System Commands:**
`!status` - System status
`!system` - System information
`!history` - Command history

**SSH Commands:**
`!ssh_list` - List SSH servers
`!ssh_connect <id>` - Connect to server
`!ssh_exec <id> <cmd>` - Execute command
`!ssh_add <name> <host> <user> [pwd]` - Add server

**Examples:**
`!ping google.com`
`!scan 192.168.1.1`
`!location 8.8.8.8`

⚡ *For authorized security testing only*
                """
                await ctx.send(help_text)
            
            @self.bot.command(name='system')
            async def system_cmd(ctx):
                result = self.handler.execute("system", "discord")
                if result.get('data'):
                    data = result['data']
                    msg = f"**System Info:**\nHost: {data.get('hostname')}\nOS: {data.get('system')} {data.get('release')}\nCPU: {data.get('cpu_percent')}%\nRAM: {data.get('memory_percent')}%\nDisk: {data.get('disk_percent')}%"
                    await ctx.send(msg)
                else:
                    await ctx.send(f"```{result.get('output', '')[:500]}```")
            
            @self.bot.command(name='history')
            async def history_cmd(ctx, limit: int = 10):
                result = self.handler.execute(f"history {limit}", "discord")
                await ctx.send(f"```{result.get('output', '')[:1000]}```")
            
            @self.bot.command(name='ssh_list')
            async def ssh_list_cmd(ctx):
                result = self.handler.execute("ssh_list", "discord")
                if result.get('data'):
                    servers = result['data']
                    if servers:
                        msg = "**SSH Servers:**\n"
                        for s in servers:
                            status = "🟢" if s.get('status') == 'connected' else "🔴"
                            msg += f"{status} `{s['id']}` - {s['name']} ({s['host']}:{s['port']})\n"
                        await ctx.send(msg)
                    else:
                        await ctx.send("No SSH servers configured")
                else:
                    await ctx.send(f"```{result.get('output', '')[:500]}```")
            
            @self.bot.command(name='ssh_add')
            async def ssh_add_cmd(ctx, name: str, host: str, username: str, password: str = None, port: int = 22):
                result = self.handler.execute(f"ssh_add {name} {host} {username} {password or ''} {port}", "discord")
                await ctx.send(result.get('output', 'SSH server added' if result['success'] else 'Failed'))
            
            @self.bot.command(name='ssh_connect')
            async def ssh_connect_cmd(ctx, server_id: str):
                result = self.handler.execute(f"ssh_connect {server_id}", "discord")
                await ctx.send(result.get('output', 'Connected' if result['success'] else 'Failed'))
            
            @self.bot.command(name='ssh_exec')
            async def ssh_exec_cmd(ctx, server_id: str, *, command: str):
                await ctx.send(f"💻 Executing on {server_id}...")
                result = self.handler.execute(f"ssh_exec {server_id} {command}", "discord")
                await ctx.send(f"```{result.get('output', '')[:1900]}```")
            
            @self.bot.command(name='ssh_disconnect')
            async def ssh_disconnect_cmd(ctx, server_id: str = None):
                result = self.handler.execute(f"ssh_disconnect {server_id}" if server_id else "ssh_disconnect", "discord")
                await ctx.send(result.get('output', 'Disconnected'))
            
            self.running = True
            await self.bot.start(self.config['token'])
            return True
            
        except Exception as e:
            logger.error(f"Failed to start Discord bot: {e}")
            return False
    
    def start_bot_thread(self):
        if self.config.get('enabled') and self.config.get('token'):
            thread = threading.Thread(target=self._run_bot, daemon=True)
            thread.start()
            return True
        return False
    
    def _run_bot(self):
        try:
            asyncio.run(self.start())
        except Exception as e:
            logger.error(f"Discord bot error: {e}")

# =====================
# TELEGRAM BOT
# =====================
class TelegramBot:
    def __init__(self, command_handler, db: DatabaseManager):
        self.handler = command_handler
        self.db = db
        self.config = self.load_config()
        self.client = None
        self.running = False
    
    def load_config(self) -> Dict:
        try:
            if os.path.exists(TELEGRAM_CONFIG_FILE):
                with open(TELEGRAM_CONFIG_FILE, 'r') as f:
                    return json.load(f)
        except:
            pass
        return {"enabled": False, "bot_token": ""}
    
    def save_config(self, bot_token: str, enabled: bool = True) -> bool:
        try:
            config = {"bot_token": bot_token, "enabled": enabled}
            with open(TELEGRAM_CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=4)
            self.config = config
            return True
        except Exception as e:
            logger.error(f"Failed to save Telegram config: {e}")
            return False
    
    async def start(self):
        if not TELETHON_AVAILABLE:
            logger.error("Telethon not installed")
            return False
        
        if not self.config.get('bot_token'):
            logger.error("Telegram bot token not configured")
            return False
        
        try:
            self.client = TelegramClient('spyke_session', api_id=1, api_hash='dummy')
            await self.client.start(bot_token=self.config['bot_token'])
            
            @self.client.on(events.NewMessage(pattern='/start'))
            async def start_handler(event):
                await event.reply("🐅 **Spyke Tiger Ready!**\n\nUse /help for commands")
            
            @self.client.on(events.NewMessage(pattern='/help'))
            async def help_handler(event):
                help_text = """
🐅 **Spyke Tiger Commands**

/help - Show this help
/ping <target> - Ping a target
/scan <target> - Port scan
/traceroute <target> - Trace route
/dns <domain> - DNS lookup
/whois <domain> - WHOIS lookup
/location <ip> - IP geolocation
/status - System status
/system - System info
/history - Command history

/ssh_list - List SSH servers
/ssh_add <name> <host> <user> <pwd> - Add server
/ssh_connect <id> - Connect to server
/ssh_exec <id> <cmd> - Execute command

**Examples:**
/ping google.com
/scan 192.168.1.1
/location 8.8.8.8
                """
                await event.reply(help_text)
            
            @self.client.on(events.NewMessage(pattern='/ping'))
            async def ping_handler(event):
                msg = event.message.message
                parts = msg.split()
                target = parts[1] if len(parts) > 1 else "8.8.8.8"
                result = self.handler.execute(f"ping {target}", "telegram")
                await event.reply(f"🏓 {result.get('output', '')[:500]}")
            
            @self.client.on(events.NewMessage(pattern='/scan'))
            async def scan_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 2:
                    await event.reply("Usage: /scan <target>")
                    return
                target = parts[1]
                await event.reply(f"🔍 Scanning {target}...")
                result = self.handler.execute(f"scan {target}", "telegram")
                await event.reply(f"```{result.get('output', '')[:1000]}```")
            
            @self.client.on(events.NewMessage(pattern='/traceroute'))
            async def traceroute_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 2:
                    await event.reply("Usage: /traceroute <target>")
                    return
                target = parts[1]
                await event.reply(f"🛣️ Tracing route to {target}...")
                result = self.handler.execute(f"traceroute {target}", "telegram")
                await event.reply(f"```{result.get('output', '')[:1000]}```")
            
            @self.client.on(events.NewMessage(pattern='/dns'))
            async def dns_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 2:
                    await event.reply("Usage: /dns <domain>")
                    return
                domain = parts[1]
                result = self.handler.execute(f"dns {domain}", "telegram")
                await event.reply(f"```{result.get('output', '')[:500]}```")
            
            @self.client.on(events.NewMessage(pattern='/whois'))
            async def whois_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 2:
                    await event.reply("Usage: /whois <domain>")
                    return
                domain = parts[1]
                result = self.handler.execute(f"whois {domain}", "telegram")
                await event.reply(f"```{result.get('output', '')[:1000]}```")
            
            @self.client.on(events.NewMessage(pattern='/location'))
            async def location_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 2:
                    await event.reply("Usage: /location <ip>")
                    return
                ip = parts[1]
                result = self.handler.execute(f"location {ip}", "telegram")
                if result.get('success') and result.get('data'):
                    data = result['data']
                    await event.reply(f"📍 **Location for {ip}**\n{data.get('location', 'Unknown')}\nISP: {data.get('isp', 'Unknown')}")
                else:
                    await event.reply(f"❌ {result.get('output', 'Location lookup failed')}")
            
            @self.client.on(events.NewMessage(pattern='/status'))
            async def status_handler(event):
                result = self.handler.execute("status", "telegram")
                await event.reply(f"```{result.get('output', '')[:800]}```")
            
            @self.client.on(events.NewMessage(pattern='/system'))
            async def system_handler(event):
                result = self.handler.execute("system", "telegram")
                if result.get('data'):
                    data = result['data']
                    msg = f"**System Info:**\nHost: {data.get('hostname')}\nOS: {data.get('system')}\nCPU: {data.get('cpu_percent')}%\nRAM: {data.get('memory_percent')}%"
                    await event.reply(msg)
                else:
                    await event.reply(f"```{result.get('output', '')[:500]}```")
            
            @self.client.on(events.NewMessage(pattern='/history'))
            async def history_handler(event):
                result = self.handler.execute("history 10", "telegram")
                await event.reply(f"```{result.get('output', '')[:800]}```")
            
            @self.client.on(events.NewMessage(pattern='/ssh_list'))
            async def ssh_list_handler(event):
                result = self.handler.execute("ssh_list", "telegram")
                if result.get('data'):
                    servers = result['data']
                    if servers:
                        msg = "*SSH Servers:*\n"
                        for s in servers:
                            status = "✓" if s.get('status') == 'connected' else "○"
                            msg += f"{status} `{s['id']}` - {s['name']} ({s['host']})\n"
                        await event.reply(msg)
                    else:
                        await event.reply("No SSH servers configured")
                else:
                    await event.reply(result.get('output', 'No servers'))
            
            @self.client.on(events.NewMessage(pattern='/ssh_add'))
            async def ssh_add_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 5:
                    await event.reply("Usage: /ssh_add <name> <host> <username> <password> [port]")
                    return
                name, host, username, password = parts[1], parts[2], parts[3], parts[4]
                port = int(parts[5]) if len(parts) > 5 else 22
                result = self.handler.execute(f"ssh_add {name} {host} {username} {password} {port}", "telegram")
                await event.reply(result.get('output', 'SSH server added' if result['success'] else 'Failed'))
            
            @self.client.on(events.NewMessage(pattern='/ssh_connect'))
            async def ssh_connect_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 2:
                    await event.reply("Usage: /ssh_connect <server_id>")
                    return
                server_id = parts[1]
                result = self.handler.execute(f"ssh_connect {server_id}", "telegram")
                await event.reply(result.get('output', 'Connected' if result['success'] else 'Failed'))
            
            @self.client.on(events.NewMessage(pattern='/ssh_exec'))
            async def ssh_exec_handler(event):
                msg = event.message.message
                parts = msg.split()
                if len(parts) < 3:
                    await event.reply("Usage: /ssh_exec <server_id> <command>")
                    return
                server_id = parts[1]
                command = ' '.join(parts[2:])
                result = self.handler.execute(f"ssh_exec {server_id} {command}", "telegram")
                await event.reply(f"```{result.get('output', '')[:1000]}```")
            
            @self.client.on(events.NewMessage(pattern='/ssh_disconnect'))
            async def ssh_disconnect_handler(event):
                msg = event.message.message
                parts = msg.split()
                server_id = parts[1] if len(parts) > 1 else None
                cmd = f"ssh_disconnect {server_id}" if server_id else "ssh_disconnect"
                result = self.handler.execute(cmd, "telegram")
                await event.reply(result.get('output', 'Disconnected'))
            
            print(f"{Colors.ORANGE}✅ Telegram bot started{Colors.RESET}")
            self.running = True
            await self.client.run_until_disconnected()
            return True
            
        except Exception as e:
            logger.error(f"Failed to start Telegram bot: {e}")
            return False
    
    def start_bot_thread(self):
        if self.config.get('enabled') and self.config.get('bot_token'):
            thread = threading.Thread(target=self._run_bot, daemon=True)
            thread.start()
            return True
        return False
    
    def _run_bot(self):
        try:
            asyncio.run(self.start())
        except Exception as e:
            logger.error(f"Telegram bot error: {e}")

# =====================
# SLACK BOT
# =====================
class SlackBot:
    def __init__(self, command_handler, db: DatabaseManager):
        self.handler = command_handler
        self.db = db
        self.config = self.load_config()
        self.client = None
        self.running = False
    
    def load_config(self) -> Dict:
        try:
            if os.path.exists(SLACK_CONFIG_FILE):
                with open(SLACK_CONFIG_FILE, 'r') as f:
                    return json.load(f)
        except:
            pass
        return {"enabled": False, "bot_token": "", "channel_id": ""}
    
    def save_config(self, bot_token: str, channel_id: str = "", enabled: bool = True) -> bool:
        try:
            config = {"bot_token": bot_token, "channel_id": channel_id, "enabled": enabled}
            with open(SLACK_CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=4)
            self.config = config
            return True
        except Exception as e:
            logger.error(f"Failed to save Slack config: {e}")
            return False
    
    def start(self):
        if not SLACK_AVAILABLE:
            logger.error("Slack SDK not installed")
            return False
        
        if not self.config.get('bot_token'):
            logger.error("Slack bot token not configured")
            return False
        
        try:
            self.client = WebClient(token=self.config['bot_token'])
            response = self.client.auth_test()
            
            if response.get('ok'):
                print(f"{Colors.ORANGE}✅ Slack bot connected as {response.get('user')}{Colors.RESET}")
                self.running = True
                self._monitor_slack()
                return True
            else:
                logger.error("Slack auth failed")
                return False
                
        except Exception as e:
            logger.error(f"Failed to start Slack bot: {e}")
            return False
    
    def _monitor_slack(self):
        last_ts = {}
        
        while self.running:
            try:
                if self.config.get('channel_id'):
                    response = self.client.conversations_history(
                        channel=self.config['channel_id'],
                        limit=5
                    )
                    
                    if response.get('ok'):
                        for msg in response.get('messages', []):
                            ts = msg.get('ts')
                            text = msg.get('text', '')
                            user = msg.get('user')
                            
                            if text and text.startswith('!'):
                                if ts not in last_ts:
                                    last_ts[ts] = True
                                    cmd = text[1:].strip()
                                    result = self.handler.execute(cmd, "slack")
                                    output = result.get('output', '')[:500]
                                    self.client.chat_postMessage(
                                        channel=self.config['channel_id'],
                                        text=f"```{output}```"
                                    )
                
                time.sleep(3)
                
            except Exception as e:
                logger.error(f"Slack monitoring error: {e}")
                time.sleep(10)
    
    def start_bot_thread(self):
        if self.config.get('enabled') and self.config.get('bot_token'):
            thread = threading.Thread(target=self.start, daemon=True)
            thread.start()
            return True
        return False

# =====================
# WEB SERVER FOR COMMAND INTERFACE
# =====================
WEB_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Spyke Tiger | Command Center</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            min-height: 100vh;
            background: radial-gradient(circle at 20% 30%, #1a0804, #0a0301);
            font-family: 'Segoe UI', 'Orbitron', 'Fira Code', monospace;
            display: flex;
            justify-content: center;
            align-items: center;
            padding: 1.5rem;
        }

        .spyke-panel {
            max-width: 900px;
            width: 100%;
            background: rgba(10, 5, 3, 0.75);
            backdrop-filter: blur(12px);
            border-radius: 2rem;
            border: 1px solid #ff4d1e;
            box-shadow: 0 25px 45px rgba(0, 0, 0, 0.5), inset 0 0 0 2px rgba(255, 60, 0, 0.2);
            padding: 1.8rem 2rem;
        }

        .tiger-header {
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            flex-wrap: wrap;
            margin-bottom: 1.2rem;
            border-bottom: 2px solid #ff4d1e;
            padding-bottom: 0.75rem;
        }

        .logo {
            display: flex;
            align-items: center;
            gap: 12px;
        }

        .logo-icon {
            font-size: 2.2rem;
        }

        h1 {
            font-size: 2rem;
            font-weight: 800;
            letter-spacing: 3px;
            background: linear-gradient(135deg, #ff6a2c, #ff2e00);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }

        .status-badge {
            background: #ff2e0066;
            border: 1px solid #ff6622;
            padding: 0.3rem 0.8rem;
            border-radius: 40px;
            font-size: 0.7rem;
            font-weight: bold;
            color: #ffbb99;
        }

        .sub {
            color: #ff9966;
            margin-bottom: 1.5rem;
            font-size: 0.8rem;
            border-left: 3px solid #ff4a1a;
            padding-left: 1rem;
        }

        .input-group {
            display: flex;
            gap: 12px;
            align-items: center;
            background: rgba(0, 0, 0, 0.5);
            border-radius: 60px;
            padding: 0.3rem 0.3rem 0.3rem 1.5rem;
            border: 1px solid #ff5722;
            margin: 1.5rem 0;
        }

        .cmd-prompt {
            font-weight: bold;
            color: #ff8c5a;
            font-size: 1.2rem;
        }

        #commandInput {
            flex: 1;
            background: transparent;
            border: none;
            padding: 0.9rem 0.2rem;
            font-size: 1rem;
            font-family: monospace;
            color: #ffccaa;
            outline: none;
        }

        .glow-button {
            background: linear-gradient(145deg, #e34d1c, #b12a00);
            border: none;
            padding: 0.7rem 1.6rem;
            border-radius: 50px;
            font-weight: bold;
            color: #fff0e0;
            cursor: pointer;
            transition: 0.15s;
        }

        .glow-button:hover {
            background: linear-gradient(145deg, #ff632c, #d13a05);
            transform: scale(1.02);
            box-shadow: 0 0 12px #ff5722;
        }

        .output-console {
            background: #070201c9;
            border-radius: 1.2rem;
            border: 1px solid #ff5e2e;
            padding: 1rem;
            margin: 1rem 0;
            max-height: 400px;
            overflow-y: auto;
            font-family: monospace;
            font-size: 0.85rem;
        }

        .console-header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
            border-bottom: 1px solid #ff642e;
            padding-bottom: 5px;
            color: #ffa26b;
        }

        .clear-console {
            background: none;
            border: none;
            color: #ff7a44;
            cursor: pointer;
        }

        .log-entry {
            border-left: 3px solid;
            padding: 6px 12px;
            background: rgba(0, 0, 0, 0.5);
            border-radius: 8px;
            margin-bottom: 8px;
            word-break: break-word;
        }

        .log-cmd { border-left-color: #ff884d; color: #ffab77; }
        .log-output { border-left-color: #ff3c00; color: #ffceaa; }
        .log-error { border-left-color: #ff2200; background: rgba(255, 30, 0, 0.15); color: #ffaa88; }

        .timestamp {
            font-size: 0.65rem;
            color: #ff8455;
            margin-right: 12px;
        }

        .info-footer {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            margin-top: 10px;
            font-size: 0.7rem;
            color: #dd7744;
            border-top: 1px dashed #ff6633;
            padding-top: 1rem;
        }

        .badge-list {
            display: flex;
            gap: 12px;
            flex-wrap: wrap;
        }

        .badge-list span {
            background: #281007;
            padding: 0.2rem 0.6rem;
            border-radius: 20px;
            border-left: 2px solid #ff4a1a;
        }

        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: #2a1005; border-radius: 10px; }
        ::-webkit-scrollbar-thumb { background: #ff5722; border-radius: 10px; }

        @media (max-width: 550px) {
            .spyke-panel { padding: 1.2rem; }
            h1 { font-size: 1.5rem; }
            .input-group { padding: 0.2rem 0.2rem 0.2rem 1rem; }
        }
    </style>
</head>
<body>
<div class="spyke-panel">
    <div class="tiger-header">
        <div class="logo">
            <div class="logo-icon">🐅⚡</div>
            <h1>SPYKE TIGER</h1>
        </div>
        <div class="status-badge">● ACTIVE | CLAW MODE</div>
    </div>
    <div class="sub">
        <span>⟫⟫ COMMAND TERMINAL v2.3.1</span>
        <span style="font-size:0.7rem">🔥 ready for orders</span>
    </div>

    <div class="input-group">
        <span class="cmd-prompt">➤❯</span>
        <input type="text" id="commandInput" placeholder="Enter command... e.g., help, ping 8.8.8.8, scan 192.168.1.1" autocomplete="off">
        <button id="executeBtn" class="glow-button">⚡ EXECUTE</button>
    </div>

    <div class="output-console">
        <div class="console-header">
            <span>🐅 OUTPUT LOG</span>
            <button id="clearConsoleBtn" class="clear-console">⟳ CLEAR</button>
        </div>
        <div id="logArea" class="log-area">
            <div class="log-entry log-output">
                <span class="timestamp">[SYSTEM]</span> 🐅 Spyke Tiger Interface Ready. Type 'help' for commands.
            </div>
        </div>
    </div>

    <div class="info-footer">
        <div class="badge-list">
            <span>help</span>
            <span>status</span>
            <span>ping</span>
            <span>scan</span>
            <span>traceroute</span>
            <span>dns</span>
            <span>whois</span>
            <span>location</span>
            <span>system</span>
            <span>history</span>
            <span>clear</span>
            <span>ssh_list</span>
        </div>
        <div style="font-size:0.7rem;">⏎ ENTER to execute | Spyke Tiger Core</div>
    </div>
</div>

<script>
    const commandInput = document.getElementById('commandInput');
    const executeBtn = document.getElementById('executeBtn');
    const logArea = document.getElementById('logArea');
    const clearConsoleBtn = document.getElementById('clearConsoleBtn');

    function addLogEntry(content, type = 'output') {
        const logDiv = document.createElement('div');
        logDiv.classList.add('log-entry', type === 'cmd' ? 'log-cmd' : (type === 'error' ? 'log-error' : 'log-output'));
        const timestamp = new Date().toLocaleTimeString();
        logDiv.innerHTML = `<span class="timestamp">[${timestamp}]</span> ${escapeHtml(content)}`;
        logArea.appendChild(logDiv);
        logDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    function escapeHtml(str) {
        if (!str) return '';
        return str.replace(/[&<>]/g, function(m) {
            if (m === '&') return '&amp;';
            if (m === '<') return '&lt;';
            if (m === '>') return '&gt;';
            return m;
        });
    }

    async function executeCommand() {
        const command = commandInput.value.trim();
        if (!command) {
            addLogEntry("No command entered.", "error");
            return;
        }

        addLogEntry(`❯ ${command}`, "cmd");
        commandInput.value = "";

        // Local commands that don't need API
        if (command.toLowerCase() === 'clear') {
            while (logArea.firstChild) {
                logArea.removeChild(logArea.firstChild);
            }
            addLogEntry("Console cleared.", "output");
            commandInput.focus();
            return;
        }

        if (command.toLowerCase() === 'help') {
            const helpText = `🐅 SPYKE TIGER COMMANDS

NETWORK COMMANDS:
  ping <target>      - Ping a target (e.g., ping google.com)
  scan <target>      - Port scan (ports 1-1000)
  traceroute <target> - Trace network route
  dns <domain>       - DNS lookup
  whois <domain>     - WHOIS lookup
  location <ip>      - IP geolocation

SYSTEM COMMANDS:
  status             - System status
  system             - System information
  history [limit]    - Command history
  clear              - Clear console

SSH COMMANDS:
  ssh_list           - List SSH servers
  ssh_add <name> <host> <user> <pwd> - Add server
  ssh_connect <id>   - Connect to server
  ssh_exec <id> <cmd> - Execute command
  ssh_disconnect [id] - Disconnect

EXAMPLES:
  ping 8.8.8.8
  scan 192.168.1.1
  traceroute google.com
  dns github.com
  whois example.com
  location 8.8.8.8

⚡ For authorized security testing only`;
            addLogEntry(helpText, "output");
            commandInput.focus();
            return;
        }

        if (command.toLowerCase() === 'status') {
            addLogEntry("Fetching status...", "output");
        }

        if (command.toLowerCase() === 'system') {
            addLogEntry("Fetching system info...", "output");
        }

        if (command.toLowerCase() === 'history') {
            addLogEntry("Fetching command history...", "output");
        }

        if (command.startsWith('ping ')) {
            const target = command.substring(5);
            addLogEntry(`🏓 Pinging ${target}...`, "output");
        }

        if (command.startsWith('scan ')) {
            const target = command.substring(5);
            addLogEntry(`🔍 Scanning ${target}...`, "output");
        }

        if (command.startsWith('traceroute ')) {
            const target = command.substring(11);
            addLogEntry(`🛣️ Tracing route to ${target}...`, "output");
        }

        // Send to server
        try {
            const response = await fetch('/api/command', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ command: command })
            });
            const result = await response.json();
            
            if (result.success) {
                if (result.output) {
                    addLogEntry(result.output, "output");
                } else if (result.data) {
                    addLogEntry(JSON.stringify(result.data, null, 2), "output");
                } else {
                    addLogEntry("Command executed successfully.", "output");
                }
            } else {
                addLogEntry(`Error: ${result.output || 'Unknown error'}`, "error");
            }
        } catch (err) {
            addLogEntry(`Connection error: ${err.message}`, "error");
        }
        
        commandInput.focus();
    }

    executeBtn.addEventListener('click', executeCommand);
    commandInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') executeCommand();
    });
    clearConsoleBtn.addEventListener('click', () => {
        while (logArea.firstChild) logArea.removeChild(logArea.firstChild);
        addLogEntry("Console cleared.", "output");
    });
    
    commandInput.focus();
</script>
</body>
</html>
"""

class WebCommandServer:
    def __init__(self, command_handler, db: DatabaseManager, port: int = 5000):
        self.handler = command_handler
        self.db = db
        self.port = port
        self.app = Flask(__name__)
        self.app.secret_key = secrets.token_hex(16)
        self.setup_routes()
    
    def setup_routes(self):
        @self.app.route('/')
        def index():
            return render_template_string(WEB_TEMPLATE)
        
        @self.app.route('/api/command', methods=['POST'])
        def api_command():
            try:
                data = request.get_json()
                command = data.get('command', '').strip()
                
                if not command:
                    return jsonify({'success': False, 'output': 'No command provided'})
                
                # Handle local commands first
                cmd_lower = command.lower()
                
                if cmd_lower == 'help':
                    return jsonify({'success': True, 'output': self._get_help_text()})
                
                if cmd_lower == 'status':
                    stats = self.db.get_stats()
                    output = f"""🐅 SPYKE TIGER STATUS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total Commands: {stats.get('total_commands', 0)}
Active Threats: {stats.get('active_threats', 0)}
Total Scans: {stats.get('total_scans', 0)}
SSH Servers: {stats.get('ssh_servers', 0)}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"""
                    return jsonify({'success': True, 'output': output})
                
                if cmd_lower == 'system':
                    info = NetworkTools.system_info()
                    output = f"""SYSTEM INFORMATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Hostname: {info.get('hostname')}
OS: {info.get('system')} {info.get('release')}
CPU Count: {info.get('cpu_count')}
CPU Usage: {info.get('cpu_percent')}%
Memory Usage: {info.get('memory_percent')}%
Disk Usage: {info.get('disk_percent')}%"""
                    return jsonify({'success': True, 'output': output})
                
                if cmd_lower.startswith('history'):
                    parts = cmd_lower.split()
                    limit = int(parts[1]) if len(parts) > 1 else 10
                    history = self.db.get_command_history(limit)
                    if history:
                        output = "COMMAND HISTORY\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                        for h in history[:limit]:
                            status = "✓" if h.get('success') else "✗"
                            output += f"[{h.get('timestamp', '')[:19]}] {status} {h.get('command', '')[:50]}\n"
                        return jsonify({'success': True, 'output': output})
                    return jsonify({'success': True, 'output': 'No command history found.'})
                
                # Execute command through handler
                result = self.handler.execute(command, "web")
                
                # Log command
                self.db.log_command(command, "web", result.get('success', False), 
                                   str(result.get('output', ''))[:500], 
                                   result.get('execution_time', 0))
                
                return jsonify(result)
                
            except Exception as e:
                logger.error(f"Web API error: {e}")
                return jsonify({'success': False, 'output': str(e)})
    
    def _get_help_text(self):
        return """🐅 SPYKE TIGER COMMANDS

NETWORK COMMANDS:
  ping <target>       - Ping a target (e.g., ping example.com)
  scan <target>       - Port scan (ports 1-1000)
  traceroute <target> - Trace network route
  dns <domain>        - DNS lookup
  whois <domain>      - WHOIS lookup
  location <ip>       - IP geolocation

SYSTEM COMMANDS:
  status              - System status
  system              - System information
  history [limit]     - Command history
  clear               - Clear console (local)

SSH COMMANDS:
  ssh_list            - List SSH servers
  ssh_add <name> <host> <user> <pwd> - Add server
  ssh_connect <id>    - Connect to server
  ssh_exec <id> <cmd> - Execute command
  ssh_disconnect [id] - Disconnect from server

EXAMPLES:
  ping 127.0.0.7
  scan 192.168.1.1
  traceroute example.com
  dns cloudflare.com
  whois example.com
  location 127.0.0.7 
  ssh_add myserver 192.168.1.100 root password123
  ssh_exec myserver "ls -la"

⚡ For authorized security testing only"""
    
    def start(self):
        """Start web server in a thread"""
        thread = threading.Thread(target=self._run_server, daemon=True)
        thread.start()
        local_ip = NetworkTools.get_local_ip() if hasattr(NetworkTools, 'get_local_ip') else '127.0.0.1'
        print(f"{Colors.ORANGE}🌐 Web interface: http://{local_ip}:{self.port}{Colors.RESET}")
        print(f"{Colors.ORANGE}   Press Ctrl+C to stop the server{Colors.RESET}")
    
    def _run_server(self):
        try:
            self.app.run(host='0.0.0.0', port=self.port, debug=False, use_reloader=False)
        except Exception as e:
            logger.error(f"Web server error: {e}")

# =====================
# COMMAND HANDLER
# =====================
class CommandHandler:
    def __init__(self, db: DatabaseManager, ssh_manager: SSHManager):
        self.db = db
        self.ssh = ssh_manager
        self.tools = NetworkTools()
    
    def execute(self, command: str, source: str = "local") -> Dict[str, Any]:
        start_time = time.time()
        
        parts = command.strip().split()
        if not parts:
            return {'success': False, 'output': 'Empty command', 'execution_time': 0}
        
        cmd = parts[0].lower()
        args = parts[1:]
        
        # Command routing
        if cmd == 'ping':
            return self._cmd_ping(args)
        elif cmd == 'scan':
            return self._cmd_scan(args)
        elif cmd == 'traceroute' or cmd == 'tracert':
            return self._cmd_traceroute(args)
        elif cmd == 'dns' or cmd == 'dig':
            return self._cmd_dns(args)
        elif cmd == 'whois':
            return self._cmd_whois(args)
        elif cmd == 'location':
            return self._cmd_location(args)
        elif cmd == 'system':
            return self._cmd_system()
        elif cmd == 'status':
            return self._cmd_status()
        elif cmd == 'history':
            return self._cmd_history(args)
        elif cmd == 'ssh_list':
            return self._cmd_ssh_list()
        elif cmd == 'ssh_add':
            return self._cmd_ssh_add(args)
        elif cmd == 'ssh_connect':
            return self._cmd_ssh_connect(args)
        elif cmd == 'ssh_exec':
            return self._cmd_ssh_exec(args)
        elif cmd == 'ssh_disconnect':
            return self._cmd_ssh_disconnect(args)
        elif cmd == 'clear':
            return {'success': True, 'output': 'Console cleared (local)', 'execution_time': 0}
        elif cmd == 'help':
            return self._cmd_help()
        else:
            return self._cmd_generic(command)
    
    def _cmd_ping(self, args) -> Dict:
        if not args:
            return {'success': False, 'output': 'Usage: ping <target>', 'execution_time': 0}
        target = args[0]
        result = self.tools.ping(target)
        return {'success': result['success'], 'output': result.get('output', result.get('error', 'Ping failed')), 'execution_time': 0}
    
    def _cmd_scan(self, args) -> Dict:
        if not args:
            return {'success': False, 'output': 'Usage: scan <target> [ports]', 'execution_time': 0}
        target = args[0]
        ports = args[1] if len(args) > 1 else "1-1000"
        result = self.tools.scan_ports(target, ports)
        return {'success': result['success'], 'output': result.get('output', result.get('error', 'Scan failed')), 'execution_time': 0}
    
    def _cmd_traceroute(self, args) -> Dict:
        if not args:
            return {'success': False, 'output': 'Usage: traceroute <target>', 'execution_time': 0}
        target = args[0]
        result = self.tools.traceroute(target)
        return {'success': result['success'], 'output': result.get('output', result.get('error', 'Traceroute failed')), 'execution_time': 0}
    
    def _cmd_dns(self, args) -> Dict:
        if not args:
            return {'success': False, 'output': 'Usage: dns <domain>', 'execution_time': 0}
        domain = args[0]
        result = self.tools.dns_lookup(domain)
        return {'success': result['success'], 'output': result.get('output', result.get('error', 'DNS lookup failed')), 'execution_time': 0}
    
    def _cmd_whois(self, args) -> Dict:
        if not args:
            return {'success': False, 'output': 'Usage: whois <domain>', 'execution_time': 0}
        domain = args[0]
        result = self.tools.whois(domain)
        return {'success': result['success'], 'output': result.get('output', result.get('error', 'WHOIS lookup failed')), 'execution_time': 0}
    
    def _cmd_location(self, args) -> Dict:
        if not args:
            return {'success': False, 'output': 'Usage: location <ip>', 'execution_time': 0}
        ip = args[0]
        result = self.tools.get_ip_location(ip)
        return {'success': result['success'], 'data': result, 'execution_time': 0}
    
    def _cmd_system(self) -> Dict:
        info = self.tools.system_info()
        return {'success': True, 'data': info, 'execution_time': 0}
    
    def _cmd_status(self) -> Dict:
        stats = self.db.get_stats()
        return {'success': True, 'data': stats, 'execution_time': 0}
    
    def _cmd_history(self, args) -> Dict:
        limit = int(args[0]) if args and args[0].isdigit() else 20
        history = self.db.get_command_history(limit)
        if history:
            output = "Command History:\n"
            for h in history[:limit]:
                status = "✓" if h.get('success') else "✗"
                output += f"[{h.get('timestamp', '')[:19]}] {status} {h.get('command', '')[:60]}\n"
            return {'success': True, 'output': output, 'execution_time': 0}
        return {'success': True, 'output': 'No command history found.', 'execution_time': 0}
    
    def _cmd_ssh_list(self) -> Dict:
        servers = self.ssh.list_servers()
        return {'success': True, 'data': servers, 'execution_time': 0}
    
    def _cmd_ssh_add(self, args) -> Dict:
        if len(args) < 4:
            return {'success': False, 'output': 'Usage: ssh_add <name> <host> <username> <password> [port]', 'execution_time': 0}
        name, host, username, password = args[0], args[1], args[2], args[3]
        port = int(args[4]) if len(args) > 4 else 22
        result = self.ssh.add_server(name, host, username, password, port)
        return {'success': result['success'], 'output': result.get('message', result.get('error', 'Failed')), 'execution_time': 0}
    
    def _cmd_ssh_connect(self, args) -> Dict:
        if not args:
            return {'success': False, 'output': 'Usage: ssh_connect <server_id>', 'execution_time': 0}
        server_id = args[0]
        result = self.ssh.connect(server_id)
        return {'success': result['success'], 'output': result.get('message', result.get('error', 'Failed')), 'execution_time': 0}
    
    def _cmd_ssh_exec(self, args) -> Dict:
        if len(args) < 2:
            return {'success': False, 'output': 'Usage: ssh_exec <server_id> <command>', 'execution_time': 0}
        server_id = args[0]
        command = ' '.join(args[1:])
        result = self.ssh.execute(server_id, command)
        return {'success': result['success'], 'output': result.get('output', result.get('error', 'Failed')), 'execution_time': 0}
    
    def _cmd_ssh_disconnect(self, args) -> Dict:
        server_id = args[0] if args else None
        self.ssh.disconnect(server_id)
        return {'success': True, 'output': 'Disconnected' if server_id else 'Disconnected all', 'execution_time': 0}
    
    def _cmd_help(self) -> Dict:
        help_text = self._get_help_text()
        return {'success': True, 'output': help_text, 'execution_time': 0}
    
    def _cmd_generic(self, command: str) -> Dict:
        try:
            result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
            return {
                'success': result.returncode == 0,
                'output': result.stdout if result.stdout else result.stderr,
                'execution_time': 0
            }
        except subprocess.TimeoutExpired:
            return {'success': False, 'output': 'Command timed out', 'execution_time': 0}
        except Exception as e:
            return {'success': False, 'output': f'Error: {str(e)}', 'execution_time': 0}
    
    def _get_help_text(self) -> str:
        return """🐅 SPYKE TIGER - Complete Command Reference

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
NETWORK COMMANDS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ping <target>       - ICMP ping to target
  scan <target>       - Port scan (1-1000)
  traceroute <target> - Trace network route
  dns <domain>        - DNS lookup
  whois <domain>      - WHOIS information
  location <ip>       - IP geolocation

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SYSTEM COMMANDS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  status              - System status and stats
  system              - Detailed system information
  history [limit]     - Command history
  clear               - Clear console (local)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SSH COMMANDS:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ssh_list            - List all configured SSH servers
  ssh_add <name> <host> <user> <pwd> - Add SSH server
  ssh_connect <id>    - Connect to SSH server
  ssh_exec <id> <cmd> - Execute command on server
  ssh_disconnect [id] - Disconnect from server

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXAMPLES:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ping 127.0.0.7
  scan 192.168.1.1
  traceroute example.com
  dns example.com
  whois example.com
  location 127.0.0.7
  ssh_add myserver 192.168.1.100 root password123
  ssh_exec myserver "ls -la /var/log"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⚡ For authorized security testing only
🐅 Spyke Tiger v2.3.1 - Red/Orange Fury"""

# =====================
# MAIN APPLICATION
# =====================
class SpykeTiger:
    def __init__(self):
        self.db = DatabaseManager()
        self.ssh = SSHManager(self.db)
        self.handler = CommandHandler(self.db, self.ssh)
        self.discord_bot = DiscordBot(self.handler, self.db)
        self.telegram_bot = TelegramBot(self.handler, self.db)
        self.slack_bot = SlackBot(self.handler, self.db)
        self.web_server = WebCommandServer(self.handler, self.db, port=5000)
        self.running = True
    
    def print_banner(self):
        banner = f"""
{Colors.RED}╔══════════════════════════════════════════════════════════════════╗
║{Colors.ORANGE}                    🐅 SPYKE TIGER v2.3.1                         {Colors.RED}║
╠══════════════════════════════════════════════════════════════════╣
║{Colors.ORANGE}  • Web-based Command Interface    • Discord Bot Integration    {Colors.RED}║
║{Colors.ORANGE}  • Telegram Bot Integration       • Slack Bot Integration      {Colors.RED}║
║{Colors.ORANGE}  • SSH Remote Command Execution   • Network Scanning Tools      {Colors.RED}║
║{Colors.ORANGE}  • DNS/WHOIS Lookup               • IP Geolocation             {Colors.RED}║
╠══════════════════════════════════════════════════════════════════╣
║{Colors.ORANGE}            🔥 RED/ORANGE THEME - CLAW MODE ACTIVE 🔥            {Colors.RED}║
╚══════════════════════════════════════════════════════════════════╝{Colors.RESET}

{Colors.ORANGE}💡 Commands can be sent via:
   • Web Interface: http://localhost:5000
   • Discord: Use !command
   • Telegram: Use /command
   • Slack: Use !command
   • Local Terminal: Type command directly{Colors.RESET}
        """
        print(banner)
    
    def setup_bots(self):
        print(f"\n{Colors.ORANGE}🤖 SPYKE TIGER - Bot Configuration{Colors.RESET}")
        print(f"{Colors.ORANGE}{'='*50}{Colors.RESET}")
        
        # Discord setup
        setup_discord = input(f"{Colors.RED}Setup Discord bot? (y/n): {Colors.RESET}").strip().lower()
        if setup_discord == 'y':
            token = input(f"{Colors.ORANGE}Enter Discord bot token: {Colors.RESET}").strip()
            prefix = input(f"{Colors.ORANGE}Command prefix (default: !): {Colors.RESET}").strip() or "!"
            if self.discord_bot.save_config(token, True, prefix):
                print(f"{Colors.RED}✅ Discord configured{Colors.RESET}")
                self.discord_bot.start_bot_thread()
        
        # Telegram setup
        setup_telegram = input(f"\n{Colors.RED}Setup Telegram bot? (y/n): {Colors.RESET}").strip().lower()
        if setup_telegram == 'y':
            token = input(f"{Colors.ORANGE}Enter Telegram bot token: {Colors.RESET}").strip()
            if self.telegram_bot.save_config(token, True):
                print(f"{Colors.RED}✅ Telegram configured{Colors.RESET}")
                self.telegram_bot.start_bot_thread()
        
        # Slack setup
        setup_slack = input(f"\n{Colors.RED}Setup Slack bot? (y/n): {Colors.RESET}").strip().lower()
        if setup_slack == 'y':
            token = input(f"{Colors.ORANGE}Enter Slack bot token: {Colors.RESET}").strip()
            channel = input(f"{Colors.ORANGE}Enter channel ID (optional): {Colors.RESET}").strip()
            if self.slack_bot.save_config(token, channel, True):
                print(f"{Colors.RED}✅ Slack configured{Colors.RESET}")
                self.slack_bot.start_bot_thread()
    
    def interactive_shell(self):
        print(f"\n{Colors.ORANGE}🐅 Spyke Tiger Interactive Shell{Colors.RESET}")
        print(f"{Colors.RED}Type 'help' for commands, 'exit' to quit{Colors.RESET}\n")
        
        while self.running:
            try:
                prompt = f"{Colors.RED}[{Colors.ORANGE}🐅{Colors.RED}]{Colors.ORANGE} ➤ {Colors.RESET}"
                command = input(prompt).strip()
                
                if command.lower() == 'exit':
                    self.running = False
                    break
                
                if command:
                    result = self.handler.execute(command, "terminal")
                    if result.get('success'):
                        if result.get('data'):
                            print(json.dumps(result['data'], indent=2))
                        elif result.get('output'):
                            print(result['output'])
                        else:
                            print("Command executed successfully.")
                    else:
                        print(f"{Colors.RED}❌ Error: {result.get('output', 'Unknown error')}{Colors.RESET}")
                    
                    self.db.log_command(command, "terminal", result.get('success', False),
                                       str(result.get('output', ''))[:500], result.get('execution_time', 0))
            
            except KeyboardInterrupt:
                print(f"\n{Colors.ORANGE}👋 Shutting down...{Colors.RESET}")
                self.running = False
            except Exception as e:
                print(f"{Colors.RED}❌ Error: {e}{Colors.RESET}")
    
    def run(self):
        os.system('cls' if os.name == 'nt' else 'clear')
        self.print_banner()
        
        # Check dependencies
        if not PARAMIKO_AVAILABLE:
            print(f"{Colors.RED}⚠️ paramiko not installed - SSH features disabled{Colors.RESET}")
            print(f"{Colors.ORANGE}   Install with: pip install paramiko{Colors.RESET}")
        
        # Setup bots
        self.setup_bots()
        
        # Start web server
        self.web_server.start()
        
        # Start interactive shell
        self.interactive_shell()
        
        # Cleanup
        print(f"\n{Colors.ORANGE}🛑 Shutting down Spyke Tiger...{Colors.RESET}")
        self.ssh.disconnect()
        self.db.close()
        print(f"{Colors.RED}✅ Shutdown complete{Colors.RESET}")

# =====================
# MAIN ENTRY POINT
# =====================
def main():
    try:
        if sys.version_info < (3, 7):
            print("Python 3.7+ required")
            sys.exit(1)
        
        # Install required packages if missing
        required = ['paramiko', 'flask', 'discord.py', 'telethon', 'slack-sdk']
        missing = []
        
        for pkg in required:
            try:
                __import__(pkg.replace('-', '_'))
            except ImportError:
                missing.append(pkg)
        
        if missing:
            print(f"⚠️ Missing packages: {', '.join(missing)}")
            print(f"Install with: pip install {' '.join(missing)}")
            proceed = input("Continue with limited functionality? (y/n): ").strip().lower()
            if proceed != 'y':
                sys.exit(1)
        
        app = SpykeTiger()
        app.run()
        
    except KeyboardInterrupt:
        print(f"\n{Colors.ORANGE}👋 Goodbye from Spyke Tiger!{Colors.RESET}")
    except Exception as e:
        print(f"\n{Colors.RED}❌ Fatal error: {e}{Colors.RESET}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()