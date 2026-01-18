#!/bin/bash
# UCLA CS32 Monitor - Setup Script
# Run this on your target machine after copying the backend folder

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
echo "Setting up CS32 Monitor in: $SCRIPT_DIR"

# Install Python dependencies
echo "Installing Python dependencies..."
pip3 install -r "$SCRIPT_DIR/requirements.txt"

# Create logs directory
mkdir -p "$SCRIPT_DIR/logs"

# Make run.sh executable
chmod +x "$SCRIPT_DIR/run.sh"

# Check for .env file
if [ ! -f "$SCRIPT_DIR/.env" ]; then
    echo ""
    echo "Creating .env from template..."
    cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
    echo "IMPORTANT: Edit $SCRIPT_DIR/.env and add your API keys!"
fi

# Create launchd plist for macOS
PLIST_FILE="$HOME/Library/LaunchAgents/com.cs32.monitor.plist"
cat > "$PLIST_FILE" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.cs32.monitor</string>
    <key>ProgramArguments</key>
    <array>
        <string>$SCRIPT_DIR/run.sh</string>
        <string>--once</string>
    </array>
    <key>StartInterval</key>
    <integer>3600</integer>
    <key>RunAtLoad</key>
    <true/>
    <key>StandardOutPath</key>
    <string>$SCRIPT_DIR/logs/monitor.log</string>
    <key>StandardErrorPath</key>
    <string>$SCRIPT_DIR/logs/monitor.error.log</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PATH</key>
        <string>/usr/local/bin:/usr/bin:/bin:/opt/homebrew/bin</string>
    </dict>
</dict>
</plist>
EOF

echo ""
echo "Setup complete!"
echo ""
echo "Next steps:"
echo "1. Edit .env file with your API keys:"
echo "   nano $SCRIPT_DIR/.env"
echo ""
echo "2. Test the monitor:"
echo "   cd $SCRIPT_DIR && python3 monitor.py --once"
echo ""
echo "3. Start hourly monitoring:"
echo "   launchctl load $PLIST_FILE"
echo ""
echo "To stop monitoring:"
echo "   launchctl unload $PLIST_FILE"
echo ""
echo "To view logs:"
echo "   tail -f $SCRIPT_DIR/logs/monitor.log"
