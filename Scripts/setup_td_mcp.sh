#!/bin/bash
# TouchDesigner MCP — TD-side setup script
# Downloads and extracts the mcp_webserver_base.tox into HH26

set -e
cd ~/Documents/HH26

echo "Downloading TouchDesigner MCP TD files..."
curl -L -o touchdesigner-mcp-td.zip \
  "https://github.com/8beeeaaat/touchdesigner-mcp/releases/latest/download/touchdesigner-mcp-td.zip"

echo "Extracting..."
unzip -o touchdesigner-mcp-td.zip -d touchdesigner-mcp-td

echo ""
echo "✓ Done! Files are in ~/Documents/HH26/touchdesigner-mcp-td/"
echo "  The .tox to import into TouchDesigner is:"
find ~/Documents/HH26/touchdesigner-mcp-td -name "*.tox" | head -5
echo ""
echo "Next: In TouchDesigner, drag that .tox into the root of Reactive Wall.4.toe"
