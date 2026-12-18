"""print each rider's board gap (lowest, median of base, p95 of base) at shot times. usage: probe_gap.py SHOT t1 t2 ..."""
import sys, os
sys.path.insert(0, '/home/user/ev'); os.environ['NOMB'] = '1'
import bpy, reel
name = sys.argv[1]; ts = [float(x) for x in sys.argv[2:]]
cam, tmap, update = reel.SHOTS[name][1]()
for t in ts:
    update(tmap(t) if callable(tmap) else t, False)
    bpy.context.view_layer.update()
    out = []
    for r in reel.RIDERS:
        lo, med, p95 = reel.board_gap(r)
        out.append(f'{r.name[6:]}: lo {lo:+.2f} med {med:+.2f} p95 {p95:+.2f}')
    print(f'GAP {name} t={t:.2f} ' + ' | '.join(out), flush=True)
