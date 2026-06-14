"""
JARVIS — Global Hotkey Listener (standalone, optional)
Press Ctrl+Space anywhere to toggle the JARVIS orb window.
Run this as a background process alongside the Electron app.
The Electron app already handles Ctrl+Space natively via globalShortcut —
this module is a fallback for browser-only mode.
"""

import logging
import subprocess
import sys

logger = logging.getLogger("jarvis.hotkey")


def start_hotkey_listener(callback=None):
    """
    Register Ctrl+Space as a global hotkey using pynput.
    callback: function to call when hotkey is pressed.
    """
    try:
        from pynput import keyboard

        def on_activate():
            logger.info("Global hotkey activated (Ctrl+Space)")
            if callback:
                callback()
            else:
                # Default: bring JARVIS window to front via tasklist
                _toggle_jarvis_window()

        hotkeys = keyboard.GlobalHotKeys({'<ctrl>+<space>': on_activate})
        hotkeys.daemon = True
        hotkeys.start()
        logger.info("Global hotkey Ctrl+Space registered")
        return hotkeys

    except Exception as e:
        logger.error("Failed to register global hotkey: %s", e)
        return None


def _toggle_jarvis_window():
    """Attempt to bring the JARVIS Electron window to focus."""
    if sys.platform == 'win32':
        subprocess.Popen(
            ['powershell', '-Command',
             '(Get-Process | Where-Object {$_.MainWindowTitle -like "*JARVIS*"}) | ForEach-Object { $_.MainWindowHandle } | ForEach-Object { [System.Windows.Forms.Form]::FromHandle($_)?.Activate() }'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )


if __name__ == '__main__':
    import time
    logging.basicConfig(level=logging.INFO)
    listener = start_hotkey_listener()
    if listener:
        print("JARVIS hotkey listener running. Press Ctrl+Space to toggle. Ctrl+C to quit.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("Hotkey listener stopped.")
