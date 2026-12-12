#!/bin/bash
cd "$(dirname "$0")"
R="../../obt/smc70 ../../sim/m1_2026q3.csv 2026-06-10 2026-10-03 JIT=0.6 InpSetups=4"
export OBVOL=../../obt/vol_m5.txt OBVOL1=../../obt/vol_m1.txt
timeout 900 $R REINIT=20000 > x_reinit.log 2>&1 &
timeout 900 $R REINIT=20000 ALT=InpSmInt:1 > x_alt.log 2>&1 &
timeout 900 $R RESTART=30000 OFF=200 DISC=1 > x_disc.log 2>&1 &
timeout 900 $R EXT=3 HOLD=40 > x_ext.log 2>&1 &
wait
timeout 900 $R LOCKTEST=1 > x_lock1.log 2>&1
timeout 900 $R LOCKTEST=2 > x_lock2.log 2>&1
timeout 900 ../../obt/smc70 ../../sim/m1_2026q3.csv 2026-06-10 2026-10-03 JIT=0.6 InpSetups=3 RESTART=20000 > x_one_rs.log 2>&1
echo done
