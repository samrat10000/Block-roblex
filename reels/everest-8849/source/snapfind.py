import sys, numpy as np, glob, math
B=['Torso','Head','LArm','RArm','LLeg','RLeg']
def ang(q1,q2):
    d=abs(np.dot(q1,q2)); return math.degrees(2*math.acos(min(1,d)))
for fn in sorted(glob.glob('plog/*.txt')):
    rows={}
    for ln in open(fn):
        p=ln.split(); shot=p[0]; f=int(p[1]); r=p[2]; v=np.array(list(map(float,p[3:])))
        rows.setdefault(r,[]).append((f,v))
    for r,lst in rows.items():
        lst.sort(key=lambda x:x[0])
        out=[]
        for bi,b in enumerate(B+['Root']):
            sp=[ang(lst[i][1][bi*4:bi*4+4],lst[i+1][1][bi*4:bi*4+4]) for i in range(len(lst)-1)]
            sp=np.array(sp)
            if len(sp)<3: continue
            acc=np.abs(np.diff(sp))
            k=int(np.argmax(acc))
            out.append(f"{b}:max{sp.max():.0f}@{int(np.argmax(sp))} jerk{acc.max():.0f}@{k+1}")
        print(shot, r, ' | '.join(out))
