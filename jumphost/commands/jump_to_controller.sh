#!/usr/bin/env sh
# Saved jump-host commands for hopping to mock CITYPR##WLC controllers.
# Usage: sh /home/netops/jumphost/commands/jump_to_controller.sh NYCPR01WLC

CONTROLLER="${1:-NYCPR01WLC}"

case "$CONTROLLER" in
  NYCPR01WLC) IP="10.10.0.10"; SITE="New York HQ"; AP_COUNT=20 ;;
  CHIPR01WLC) IP="10.20.0.10"; SITE="Chicago Hub"; AP_COUNT=6 ;;
  DALPR01WLC) IP="10.30.0.10"; SITE="Dallas Branch"; AP_COUNT=4 ;;
  LAXPR01WLC) IP="10.40.0.10"; SITE="Los Angeles West"; AP_COUNT=7 ;;
  MIAPR01WLC) IP="10.50.0.10"; SITE="Miami South"; AP_COUNT=3 ;;
  SEAPR01WLC) IP="10.60.0.10"; SITE="Seattle North"; AP_COUNT=2 ;;
  *)
    echo "Unknown controller: $CONTROLLER" >&2
    exit 1
    ;;
esac

CITY=$(printf "%s" "$CONTROLLER" | cut -c1-3)

echo "Jumping to $CONTROLLER ($IP - $SITE)..."
echo "$ ssh netops@$IP 'show ap database'"
echo ""
echo "AP Database"
echo "-----------"
printf "%-16s %-16s %-8s %-14s %-12s %s\n" "Name" "Group" "AP Type" "IP Address" "Status" "Flags"
printf "%-16s %-16s %-8s %-14s %-12s %s\n" "----" "-----" "-------" "----------" "------" "-----"

i=1
while [ "$i" -le "$AP_COUNT" ]; do
  FLOOR=$(( (i - 1) / 5 + 1 ))
  AP_NAME=$(printf "%s-FL%d-AP%02d" "$CITY" "$FLOOR" "$i")
  STATUS="Up 14d:2h"
  FLAGS="2"
  if [ "$i" -eq 2 ] && { [ "$CONTROLLER" = "NYCPR01WLC" ] || [ "$CONTROLLER" = "DALPR01WLC" ]; }; then
    STATUS="Down"
    FLAGS=""
  fi
  printf "%-16s %-16s %-8s %-14s %-12s %s\n" "$AP_NAME" "$SITE" "AP-515" "10.10.1.$((10 + i))" "$STATUS" "$FLAGS"
  i=$((i + 1))
done
