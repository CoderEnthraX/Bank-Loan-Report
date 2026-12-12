#!/bin/bash
# one mix: mixes.sh NAME "EA inputs" twin-args...   (EA: SMC only; twin from the EA's first bar)
cd "$(dirname "$0")"
NAME="$1"; EAIN="$2"; shift 2
OBVOL=../../obt/vol_m5.txt timeout 900 ../../obt/smcdbg ../../sim/m1_2026q3.csv 2026-06-10 2026-10-03 JIT=0.6 InpSetups=2 $EAIN > r_$NAME.log 2>&1
T0=$(grep -m1 'SMSEL' r_$NAME.log | sed 's/.*SMSEL \([0-9]*\).*/\1/')
timeout 900 python3 -I ../smc_twin.py ../../entry/cache_M1.npz $T0 1790985600 "$@" > tw_$NAME.txt
echo "== $NAME: $(python3 -I cmp_sel.py r_$NAME.log tw_$NAME.txt | tr '\n' ' ')"
