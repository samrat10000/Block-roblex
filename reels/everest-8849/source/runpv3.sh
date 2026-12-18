#!/bin/bash
cd /home/user/ev
for spec in "O1_eyes 12" "O2_black 14" "O3_boards 8" "A_top 24" "P_drop 6" "P_drop 18" "P_drop 36" "P_drop 42" "P_drop 48"; do
  set -- $spec
  [ -f pv3/${1}_$(printf %04d $2).png ] && continue
  THREADS=4 /home/user/venv/bin/python reel.py $1 540 960 12 1 /home/user/ev/pv3 $2 $(($2+1)) > pv3/$1_$2.log 2>&1
  echo "$1 $2 done $(date +%T)" >> pv3/progress
done
echo ALLDONE >> pv3/progress
