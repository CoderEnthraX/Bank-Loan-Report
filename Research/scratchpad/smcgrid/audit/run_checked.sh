#!/bin/bash
# v7.0.1 EA run-time audit: the EA on the broker simulator built by ../../obt/build_sr3s.sh (array bounds, zero divide and cast checks in
# trap mode), 12 scenarios under gdb. A failed check stops the run with SIGILL and a backtrace in the scenario's log.
#   bash ../../obt/build_sr3s.sh ../../../../MetaTrader5/AuctionRetestSniperSmcEA.mq5 smc70s && bash run_checked.sh
LOG="$(cd "$(dirname "$0")" && pwd)/logs"; mkdir -p "$LOG"
cd "$(dirname "$0")/../../obt"
export OBVOL=vol_m5.txt OBVOL1=vol_m1.txt
R="./smc70s ../sim/m1_2026q3.csv 2026-06-10 2026-10-03 JIT=0.6"
run() { local name=$1; shift; timeout 2400 gdb -q -batch -ex run -ex bt --args $R "$@" > "$LOG/$name.log" 2>&1; echo "$name: $(grep -c 'SIGILL\|SIGFPE\|SIGSEGV' "$LOG/$name.log") signals, $(grep -m1 -o 'exited normally\|exited with code [0-9]*' "$LOG/$name.log")"; }
run grid InpSetups=4 &
run none InpSetups=2 InpSmNone=1 InpSmSwing=0 InpSmEq=0 InpSmMinF=0.3 &
run altintinn InpSetups=2 InpSmAlt=1 InpSmInt=1 InpSmInn=1 &
run one_rs InpSetups=3 RESTART=20000 &
wait
run pb InpSetups=2 InpSmPbSwp=1 InpSmPbRef=1 InpSmPivK=3 InpSmInt=1 &
run d1 InpSetups=2 InpSmHtf=5 InpSmDisc=1 InpSmPct=30 InpSmInt=1 InpSmInn=1 &
run m5 InpSetups=2 InpSmHtf=1 InpSmAlt=1 InpSmOld=1 &
run pct InpSetups=2 InpSmUnit=2 InpSmBuf=0.05 InpSmHtf=4 InpSmStr=1 InpSmDisc=1 &
wait
run h1pips InpSetups=2 InpSmHtf=3 InpSmEnt=1 InpSmUnit=1 InpSmPip=0.1 InpSmBuf=5 InpSmMinF=2 &
run swp0 InpSetups=2 InpSmSwp=0 InpSmEnt=2 InpSmStp=1 InpSmBuf=0.5 InpSmExp=60 &
run reinit InpSetups=4 REINIT=20000 ALT=InpSmInt:1 &
run disc InpSetups=4 RESTART=30000 OFF=200 DISC=1 &
wait
echo ALLDONE
