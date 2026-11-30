#!/usr/bin/env bash
# SumpSense-16z bauen und optional flashen. Eine Quelle, Variante per Argument:
#   Platine:     internal | external
#   Funk:        zigbee | thread   (thread = Matter über Thread)
#   Betriebsart: router  (Netzteil, Funk immer an)
#                schlaf  (Akku, schlafendes Endgerät; nur zigbee)
# Nutzung: ./build-16z.sh <platine> <funk> <betriebsart> [upload [PORT]]
# Ausgabe: sumpsense-16z/build/<platine>-<funk>-<betriebsart>/
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SKETCH="$ROOT/sumpsense-16z"
CLI="${ARDUINO_CLI:-arduino-cli}"
PLATINE="${1:-}"
FUNK="${2:-}"
MODUS="${3:-}"
AKTION="${4:-}"
PORT="${5:-}"

usage() {
  echo "Nutzung: $0 internal|external zigbee|thread router|schlaf [upload [PORT]]" >&2
  exit 1
}

case "$PLATINE" in
  internal) BOARD=1 ;;
  external) BOARD=2 ;;
  *) usage ;;
esac
FLAGS="-DSS_BOARD=$BOARD"
case "$FUNK-$MODUS" in
  zigbee-router) OPT="ZigbeeMode=zczr,PartitionScheme=zigbee_zczr" ;;
  zigbee-schlaf) OPT="ZigbeeMode=ed,PartitionScheme=zigbee" ;;
  thread-router) OPT="ZigbeeMode=default,PartitionScheme=matter"; FLAGS="$FLAGS -DSS_THREAD=1" ;;
  thread-schlaf) echo "thread gibt es nur als router (Arduino-Matter kann keinen Schlafbetrieb)" >&2; exit 1 ;;
  *) usage ;;
esac
[[ -z "$AKTION" || "$AKTION" == upload ]] || usage

FQBN="esp32:esp32:esp32h2:$OPT,CDCOnBoot=cdc"
OUT="$SKETCH/build/$PLATINE-$FUNK-$MODUS"

echo "SumpSense-16z-$PLATINE, $FUNK, $MODUS -> ${OUT#$ROOT/}"
"$CLI" compile -b "$FQBN" --build-property "compiler.cpp.extra_flags=$FLAGS" \
  --build-path "$OUT/tmp" --output-dir "$OUT" "$SKETCH"

if [[ "$AKTION" == upload ]]; then
  if [[ -z "$PORT" ]]; then
    for c in /dev/ttyACM* /dev/ttyUSB*; do
      [[ -e "$c" ]] && PORT="$c" && break
    done
  fi
  [[ -n "$PORT" ]] || { echo "Kein Port gefunden, PORT angeben (z. B. /dev/ttyACM0)" >&2; exit 1; }
  "$CLI" upload -b "$FQBN" -p "$PORT" --input-dir "$OUT" "$SKETCH"
fi
