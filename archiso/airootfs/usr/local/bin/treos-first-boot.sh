#!/bin/bash

if [ -z "$DISPLAY" ]; then
    exec startx /usr/local/bin/treos-first-boot.sh -- :0
fi

if grep -q '^treos::' /etc/shadow; then
    PASS1=$(kdialog --password "TreOS'a Hoş Geldiniz! Yeni Şifre:")
    PASS2=$(kdialog --password "Yeni Şifre (Tekrar):")
    if [ "$PASS1" = "$PASS2" ] && [ -n "$PASS1" ]; then
        if ! printf '%s\n' "$PASS1" | sudo -n /usr/local/sbin/treos-set-password; then
            kdialog --error "Şifreniz kaydedilemedi. Lütfen tekrar deneyin."
            exit 1
        fi
        kdialog --msgbox "Şifreniz başarıyla kaydedildi! Giriş yapılıyor..."
    else
        kdialog --error "Şifreler eşleşmiyor veya boş! Lütfen tekrar deneyin."
        exit 1
    fi
fi

exec startplasma-x11
