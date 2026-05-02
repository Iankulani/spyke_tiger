#!/bin/bash
# Spyke Tiger - Linux/macOS Installation Script
# Author: Ian Carter Kulani
# Version: 2.3.1

set -e

# Colors
RED='\033[0;31m'
ORANGE='\033[0;33m'
GREEN='\033[0;32m'
NC='\033[0m' # No Color

# Banner
echo -e "${RED}"
echo "╔══════════════════════════════════════════════════════════════════╗"
echo "║${ORANGE}                    🐅 SPYKE TIGER INSTALLER                      ${RED}║"
echo "╚══════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check OS
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        OS="linux"
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
    else
        echo -e "${RED}Unsupported OS: $OSTYPE${NC}"
        exit 1
    fi
    echo -e "${GREEN}✓ Detected OS: $OS${NC}"
}

# Install dependencies based on OS
install_dependencies() {
    echo -e "${ORANGE}Installing system dependencies...${NC}"
    
    if [[ "$OS" == "linux" ]]; then
        if command -v apt-get &> /dev/null; then
            sudo apt-get update
            sudo apt-get install -y python3 python3-pip python3-venv nmap whois dnsutils traceroute net-tools curl openssh-client build-essential python3-dev libffi-dev
        elif command -v yum &> /dev/null; then
            sudo yum install -y python3 python3-pip nmap whois bind-utils traceroute net-tools curl openssh-clients gcc python3-devel libffi-devel
        elif command -v dnf &> /dev/null; then
            sudo dnf install -y python3 python3-pip nmap whois bind-utils traceroute net-tools curl openssh-clients gcc python3-devel libffi-devel
        elif command -v pacman &> /dev/null; then
            sudo pacman -S --noconfirm python python-pip nmap whois bind-tools traceroute net-tools curl openssh gcc python-virtualenv
        else
            echo -e "${RED}No supported package manager found${NC}"
            exit 1
        fi
    elif [[ "$OS" == "macos" ]]; then
        if ! command -v brew &> /dev/null; then
            echo -e "${ORANGE}Installing Homebrew...${NC}"
            /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
        fi
        brew install python3 nmap whois bind net-tools curl openssh
    fi
}

# Create virtual environment
setup_venv() {
    echo -e "${ORANGE}Creating virtual environment...${NC}"
    python3 -m venv spyke_env
    source spyke_env/bin/activate
    echo -e "${GREEN}✓ Virtual environment created${NC}"
}

# Install Python packages
install_python_packages() {
    echo -e "${ORANGE}Installing Python packages...${NC}"
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install all requirements
    if [[ -f "requirements.txt" ]]; then
        pip install -r requirements.txt
    else
        pip install paramiko flask flask-socketio cryptography psutil requests discord.py telethon slack-sdk python-nmap dnspython whois geoip2
    fi
    
    echo -e "${GREEN}✓ Python packages installed${NC}"
}

# Create directories
create_directories() {
    echo -e "${ORANGE}Creating directories...${NC}"
    mkdir -p .spyke_tiger reports scans
    echo -e "${GREEN}✓ Directories created${NC}"
}

# Create configuration
create_config() {
    echo -e "${ORANGE}Creating default configuration...${NC}"
    
    cat > .spyke_tiger/config.json << EOF
{
    "version": "2.3.1",
    "web_port": 5000,
    "log_level": "INFO",
    "themes": {
        "primary": "red",
        "secondary": "orange"
    },
    "startup": {
        "web_server": true,
        "discord_bot": false,
        "telegram_bot": false,
        "slack_bot": false
    }
}
EOF
    
    echo -e "${GREEN}✓ Configuration created${NC}"
}

# Create start script
create_start_script() {
    echo -e "${ORANGE}Creating start script...${NC}"
    
    cat > start_spyke.sh << 'EOF'
#!/bin/bash
cd "$(dirname "$0")"
source spyke_env/bin/activate
python3 spyke_tiger.py
EOF
    
    chmod +x start_spyke.sh
    echo -e "${GREEN}✓ Start script created${NC}"
}

# Create service file (Linux only)
create_service() {
    if [[ "$OS" == "linux" ]]; then
        echo -e "${ORANGE}Creating systemd service...${NC}"
        
        CURRENT_DIR=$(pwd)
        CURRENT_USER=$(whoami)
        
        sudo cat > /etc/systemd/system/spyke-tiger.service << EOF
[Unit]
Description=Spyke Tiger Security Tool
After=network.target

[Service]
Type=simple
User=$CURRENT_USER
WorkingDirectory=$CURRENT_DIR
Environment="PATH=$CURRENT_DIR/spyke_env/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
ExecStart=$CURRENT_DIR/spyke_env/bin/python3 $CURRENT_DIR/spyke_tiger.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
        
        sudo systemctl daemon-reload
        echo -e "${GREEN}✓ Service created. Use:${NC}"
        echo -e "  sudo systemctl start spyke-tiger"
        echo -e "  sudo systemctl enable spyke-tiger"
    fi
}

# Main installation
main() {
    detect_os
    install_dependencies
    setup_venv
    install_python_packages
    create_directories
    create_config
    create_start_script
    create_service
    
    echo -e "\n${GREEN}════════════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}✓ Spyke Tiger installation complete!${NC}"
    echo -e "${GREEN}════════════════════════════════════════════════════════════${NC}"
    echo -e "\n${ORANGE}To start Spyke Tiger:${NC}"
    echo -e "  1. Activate environment: ${GREEN}source spyke_env/bin/activate${NC}"
    echo -e "  2. Run: ${GREEN}python3 spyke_tiger.py${NC}"
    echo -e "  OR use the start script: ${GREEN}./start_spyke.sh${NC}"
    echo -e "\n${ORANGE}For systemd service (Linux):${NC}"
    echo -e "  ${GREEN}sudo systemctl start spyke-tiger${NC}"
    echo -e "  ${GREEN}sudo systemctl enable spyke-tiger${NC}"
    echo -e "\n${ORANGE}Web interface: ${GREEN}http://localhost:5000${NC}"
    echo -e "${ORANGE}Documentation: ${GREEN}https://github.com/spyke-tiger/docs${NC}"
    
    # Ask to start
    echo -e "\n${ORANGE}Start Spyke Tiger now? (y/n)${NC}"
    read -r start_now
    if [[ "$start_now" == "y" || "$start_now" == "Y" ]]; then
        source spyke_env/bin/activate
        python3 spyke_tiger.py
    fi
}

# Run main
main