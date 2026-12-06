#!/usr/bin/env bash

iso_name="TreOS"
iso_label="TREOS"
iso_publisher="TreOS Project"
iso_application="TreOS Live System"
iso_version="$(date +%Y.%m.%d)"
install_dir="treos"
buildmodes=('iso')
bootmodes=('bios.syslinux' 'uefi.systemd-boot')
arch="x86_64"
pacman_conf="pacman.conf"
airootfs_image_type="squashfs"
file_permissions=(
  ["/etc/passwd"]="0:0:644"
  ["/etc/shadow"]="0:0:400"
  ["/etc/group"]="0:0:644"
  ["/etc/gshadow"]="0:0:400"
  ["/etc/sudoers.d/10-wheel"]="0:0:440"
  ["/home/treos"]="1000:1000:755"
  ["/home/treos/.bash_profile"]="1000:1000:644"
)
