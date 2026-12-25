#!/bin/bash
# Alle Läufe nacheinander: Materialvarianten x Ports
# Aufruf: runall.sh /abs/pfad/KM217-WiFi.kicad_pcb /abs/pfad/run 4.5_0.02 4.2_0.02 4.8_0.02 4.5_0.03
PCB=$1; OUT=$2; shift 2
cd "$(dirname "$0")"
for mat in "$@"; do
  e=${mat%_*}; t=${mat#*_}
  for p in 1 2 3 4; do
    d=$OUT/e${e}_t${t}_p$p
    [ -f $d/result.pkl ] && continue
    echo "$(date +%T) start $d"
    ${PYTHON:-python3} model.py $PCB $d --eps $e --tand $t --port $p > $d.log 2>&1
    echo "$(date +%T) done $d $(tail -1 $d.log)"
  done
done
