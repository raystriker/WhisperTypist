#!/usr/bin/env bash
# WhisperTypist development setup for Fedora/GNOME
#
# Installs system dependencies and sets up the development environment.
# Run this once after cloning the repository.

set -euo pipefail

echo "=== WhisperTypist Development Setup ==="
echo ""

# ---- System dependencies ----
echo "Installing system packages..."
sudo dnf install -y \
    python3-devel \
    python3-gobject \
    python3-pip \
    gtk4-devel \
    libadwaita-devel \
    ibus-devel \
    gstreamer1-devel \
    gstreamer1-plugins-base \
    gstreamer1-plugins-good \
    pipewire-gstreamer \
    meson \
    ninja-build \
    desktop-file-utils \
    libappstream-glib

echo ""

# ---- Python dependencies ----
echo "Installing Python packages..."
pip install --user -e ".[dev]"

echo ""

# ---- GSettings schema (for development) ----
echo "Installing GSettings schema for development..."
mkdir -p ~/.local/share/glib-2.0/schemas/
cp data/org.whispertypist.WhisperTypist.gschema.xml ~/.local/share/glib-2.0/schemas/
glib-compile-schemas ~/.local/share/glib-2.0/schemas/

echo ""

# ---- IBus component (for development) ----
echo "Installing IBus component for development..."
mkdir -p ~/.local/share/ibus/component/
cp data/whispertypist.xml ~/.local/share/ibus/component/

echo ""

# ---- GNOME Shell extension (for development) ----
echo "Installing GNOME Shell extension for development..."
EXT_DIR=~/.local/share/gnome-shell/extensions/whispertypist@whispertypist.org
mkdir -p "$EXT_DIR"
cp gnome-extension/* "$EXT_DIR/"

echo ""
echo "=== Setup complete! ==="
echo ""
echo "Next steps:"
echo "  1. Restart IBus:          ibus restart"
echo "  2. Enable the extension:  gnome-extensions enable whispertypist@whispertypist.org"
echo "  3. Add IBus engine:       ibus engine whispertypist"
echo "  4. Start the service:     python3 bin/whispertypist-service"
echo "  5. Open preferences:      python3 bin/whispertypist-preferences"
echo ""
echo "To toggle recording: Ctrl+Alt+Space (when WhisperTypist IBus engine is active)"
echo "Or via D-Bus:        dbus-send --session --type=method_call \\"
echo "                       --dest=org.whispertypist.Service \\"
echo "                       /org/whispertypist/Service \\"
echo "                       org.whispertypist.Service.ToggleRecording"
