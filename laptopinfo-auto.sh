#!/usr/bin/bash
export PATH=/usr/local/sbin:/usr/local/bin:/usr/bin:/usr/sbin:/bin:/sbin
cd -- "$(dirname -- "$0")" || exit 1
while true; do
    echo
    echo '=== LaptopInfo | USB inventory ==='
    if [[ ! -f start.sh || ! -f LaptopInfo/scan.py ]]; then
        echo 'Missing start.sh or LaptopInfo/scan.py on USB.'
    elif /usr/bin/bash ./start.sh; then
        echo 'Scan complete.'
    else
        echo 'Scan stopped. Check the message above.'
    fi
    while true; do
        read -r -p '[P] Power off   [R] Retry   [C] Console > ' key || exit 1
        case "$key" in
            p|P|poweroff) sync; systemctl poweroff ;;
            r|R) break ;;
            c|C) exec /usr/bin/bash -l ;;
        esac
    done
done
