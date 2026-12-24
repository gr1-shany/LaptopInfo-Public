#!/bin/bash
set -eu
cd "$(dirname "$0")"
dev=$(findmnt -no SOURCE -T "$PWD")
[[ $(findmnt -no FSTYPE -T "$PWD") == vfat && $(lsblk -ndo TRAN "/dev/$(lsblk -ndo PKNAME "$dev")") == usb ]] || { echo "Run from FAT32 USB only"; exit 1; }
mount -o remount,rw "$(findmnt -no TARGET -T "$PWD")"
python3 -B LaptopInfo/scan.py
sync
echo "Ready. Wait for shutdown before removing USB."
