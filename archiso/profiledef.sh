#!/usr/bin/env bash

iso_name="TreOS"
iso_label="TREOS_$(date +%Y%m)"
iso_publisher="TreOS Project"
iso_application="TreOS Live System"
iso_version="$(date +%Y.%m.%d)"
install_dir="treos"
buildmodes=('iso')
bootmodes=('bios.syslinux' 'uefi.systemd-boot')
arch="x86_64"
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
