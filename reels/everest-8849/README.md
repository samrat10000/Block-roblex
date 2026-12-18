# 8849 — Everest snowboard reel (Block-roblex)

Frost White and Frost Black snowboard from the summit of Everest to Base Camp.
9:16, 1080x1920, 24 fps, 29.5 s, no music.

## What's here

| Folder | Contents |
|---|---|
| `video/` | The delivered premium v1 cut (25 MB) |
| `source/` | Every script used to build and render it (Blender bpy + Cycles) |
| `previews/` | Preview contact sheets and frames taken from the final at 1080p |
| `PLAN-v1.md` | Shot plan for v1 |
| `PLAN-v2-avalanche.md` | Plan for a v2 ("Avalanche"), not built yet |
| `LESSONS.md` | What we learned in this reel, including Sam's feedback |

## Shot order (premium v1)

O1_eyes, O2_black, O3_boards (intro close-ups), A_top (summit, 8,849 M title),
P_drop (push-off), B_heli, C_fpv, D_slash, E_kicker, F_cliff, G_gap, H_cross,
J_arrive (Base Camp stop), K_five (high-five), L_wide (wide Everest).

## How to rebuild

Needs Blender's Python module (`bpy` 5.x), numpy, ffmpeg and Pillow.
The riders load from the R6 FBX rigs made in the realism pass (`riders.py`, `RIG` path),
and `shots.py` adds its own folder to `sys.path`; change both paths to match your machine.

```
# one shot: SHOT W H SPP STEP OUTDIR [first last]
python reel.py A_top 540 960 10 1 frames/
# whole reel, then cut and finish
./runfinal2.sh
./assemble.sh final2 1 out/raw.mp4 540 960
./post.sh out/raw.mp4 out/premium_v1.mp4
```

Helpers: `probe_gap.py SHOT t...` prints how far each board sits from the snow,
`cu_board.py SHOT T prefix` renders low close-ups of the boards, `sheet.py OUT.png frames...`
makes contact sheets, `snapfind.py` finds pose snaps in a pose log (`NORENDER=1 POSELOG=file`).
