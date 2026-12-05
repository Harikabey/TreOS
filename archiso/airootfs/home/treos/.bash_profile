if [ -z "$DISPLAY" ] && [ "$(tty)" = "/dev/tty1" ]; then
    password_status=$(passwd -S "$USER") || exit
    password_state=$(printf '%s\n' "$password_status" | awk '{print $2}')
    if [ "$password_state" = "NP" ]; then
        printf '%s\n' "Set a password for the treos account before continuing."
        passwd || exit
    elif [ "$password_state" != "P" ]; then
        printf '%s\n' "Unable to start Plasma: the treos account password is unavailable." >&2
        exit 1
    fi
    exec startplasma-x11
fi
