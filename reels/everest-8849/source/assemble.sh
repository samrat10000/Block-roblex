#!/bin/bash
# assemble.sh SRC_DIR STEP OUT.mp4 W H [label]  -> concatenate shots in order, each frame repeated STEP times at 24 fps
SRC=$1; STEP=$2; OUT=$3; W=$4; H=$5; LABEL=${6:-1}
T=$(mktemp -d); i=0
for s in ${SHOTS:-O1_eyes O2_black O3_boards A_top P_drop B_heli C_fpv D_slash E_kicker F_cliff G_gap H_cross J_arrive K_five L_wide}; do
  for f in $(ls $SRC/${s}_*.png 2>/dev/null | sort); do
    for k in $(seq 1 $STEP); do ln -s $(readlink -f $f) $T/$(printf %05d $i).png; i=$((i+1)); done
  done
done
echo "frames $i"
ffmpeg -y -loglevel error -framerate 24 -i $T/%05d.png -vf "scale=$W:$H:flags=lanczos" -c:v libx264 -preset slow -crf 20 -pix_fmt yuv420p -movflags +faststart $OUT
rm -rf $T
