#!/bin/bash
# premium v1 full-size render: every frame at 540x960, 10 samples, motion blur. Finished shots are archived to project files.
cd /home/user/ev
OUT=/home/user/ev/final2; KEEP=/mnt/project-files/block-roblex/everest/premium/frames
mkdir -p $OUT $KEEP
for s in O1_eyes O2_black O3_boards A_top P_drop B_heli C_fpv D_slash E_kicker F_cliff G_gap H_cross J_arrive K_five L_wide; do
  if grep -q "^$s done" $OUT/progress 2>/dev/null; then continue; fi
  THREADS=4 /home/user/venv/bin/python reel.py $s 540 960 10 1 $OUT > $OUT/$s.log 2>&1
  echo "$s done $(date +%T) $(ls $OUT/${s}_*.png | wc -l)" >> $OUT/progress
  tar cf $KEEP/$s.tar -C $OUT $(cd $OUT && ls ${s}_*.png) && cp $OUT/progress $KEEP/
done
echo ALL >> $OUT/progress; cp $OUT/progress $KEEP/
