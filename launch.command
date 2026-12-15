#!/bin/bash
# Disk2Fly Launcher for macOS
# Make executable with: chmod +x launch.command
# Double-click this file to launch Disk2Fly

cd "$(dirname "$0")"
python3 app.py --open

# Keep terminal open on error
if [ $? -ne 0 ]; then
    echo ""
    echo "Une erreur s'est produite. Appuyez sur une touche pour fermer..."
    read -n 1
fi
