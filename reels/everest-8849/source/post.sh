#!/bin/bash
# post.sh IN.mp4 OUT.mp4 -> grade, soft glow, upscale to 1080x1920, titles, end hold. Target ~25 MB for the 29.5 s premium cut.
IN=$1; OUT=$2
FB=/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf
FS=/usr/share/fonts/opentype/inter/Inter-SemiBold.otf
[ -f $FS ] || FS=$FB
a() { echo "if(lt(t,$1),0,if(lt(t,$1+0.3),(t-$1)/0.3,if(lt(t,$2-0.3),1,if(lt(t,$2),($2-t)/0.3,0))))"; }
VF="scale=1080:1920:flags=lanczos,eq=contrast=1.07:saturation=1.1:gamma=0.98,format=gbrp,
split[a][b];[b]gblur=sigma=24,colorlevels=rimin=0.1:gimin=0.1:bimin=0.1[g];[a][g]blend=all_mode=screen:all_opacity=0.22,
format=yuv420p,vignette=angle=0.45,
tpad=stop_mode=clone:stop_duration=0.6,
drawtext=fontfile=$FB:text='8,849 M':fontsize=150:fontcolor=white:x=(w-tw)/2:y=h*0.34:alpha='$(a 2.3 3.6)':shadowcolor=black@0.55:shadowx=0:shadowy=5:borderw=2:bordercolor=black@0.22,
drawtext=fontfile=$FS:text='MOUNT EVEREST':fontsize=44:fontcolor=white:x=(w-tw)/2:y=h*0.34+175:alpha='$(a 2.5 3.6)':shadowcolor=black@0.6:shadowy=3:borderw=2:bordercolor=black@0.25,
drawtext=fontfile=$FS:text='BASE CAMP  5,364 M':fontsize=58:fontcolor=white:x=(w-tw)/2:y=h*0.16:alpha='$(a 22.1 23.6)':shadowcolor=black@0.6:shadowy=3:borderw=2:bordercolor=black@0.25,
drawtext=fontfile=$FB:text='TWO RIDERS. ONE MOUNTAIN.':fontsize=64:fontcolor=white:x=(w-tw)/2:y=h*0.22:alpha='$(a 26.6 27.8)':shadowcolor=black@0.55:shadowy=5:borderw=2:bordercolor=black@0.22,
drawtext=fontfile=$FB:text='BLOCK-ROBLEX':fontsize=96:fontcolor=white:x=(w-tw)/2:y=h*0.20:alpha='$(a 27.8 29.5)':shadowcolor=black@0.55:shadowy=5:borderw=2:bordercolor=black@0.22,
drawtext=fontfile=$FS:text='8849':fontsize=60:fontcolor=white:x=(w-tw)/2:y=h*0.20+120:alpha='$(a 27.95 29.5)':shadowcolor=black@0.6:shadowy=3:borderw=2:bordercolor=black@0.25"
VF=$(echo "$VF" | tr -d '\n')
ffmpeg -y -loglevel error -i $IN -filter_complex "[0:v]$VF[v]" -map "[v]" -an -c:v libx264 -preset slow -crf 18 -maxrate 7.2M -bufsize 14M -pix_fmt yuv420p -movflags +faststart $OUT
ls -la $OUT; ffprobe -v error -show_entries format=duration -of csv=p=0 $OUT
