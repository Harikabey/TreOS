if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
    if command -v startplasma-wayland >/dev/null 2>&1; then
        exec dbus-run-session startplasma-wayland
    elif command -v startplasma-x11 >/dev/null 2>&1; then
        exec startplasma-x11
    fi
fi
