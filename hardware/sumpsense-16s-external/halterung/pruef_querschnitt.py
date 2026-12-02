#!/usr/bin/env python3
# Gegenprobe mit dem KiCad-Export: Querschnitt (YZ-Projektion aller Punkte) gegen den Rohr-Innenkreis.
# platine-kicad.stl erzeugen (KICAD10_3DMODEL_DIR = KiCad-10-3D-Bibliothek):
#   kicad-cli pcb export stl -f -D KICAD10_3DMODEL_DIR=... --include-pads --user-origin 97.789x19mm -o halterung/platine-kicad.stl sumpsense-16s-external.kicad_pcb
# Aufruf: python3 pruef_querschnitt.py platine-kicad.stl
import struct,sys,math
f=open(sys.argv[1],'rb').read()
import re
P=set((round(float(m.group(2)),3),round(float(m.group(3)),3)) for m in re.finditer(rb'vertex\s+(\S+)\s+(\S+)\s+(\S+)',f))
P=list(P); R=7.25
print(len(P),'YZ-Punkte')
# Konvexe Hülle reicht für max. Radius
def hull(p):
    p=sorted(p)
    def cr(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    lo=[];up=[]
    for q in p:
        while len(lo)>=2 and cr(lo[-2],lo[-1],q)<=0: lo.pop()
        lo.append(q)
    for q in reversed(p):
        while len(up)>=2 and cr(up[-2],up[-1],q)<=0: up.pop()
        up.append(q)
    return lo[:-1]+up[:-1]
H=hull(P); print('Hülle:',H)
best=None
for iy in range(-50,51):
  for iz in range(0,4001):
    cy=iy*0.002; cz=iz*0.001
    m=max(math.hypot(y-cy,z-cz) for y,z in H)
    if best is None or m<best[0]: best=(m,cy,cz)
print('kleinster Hüllkreis: r=%.4f bei y=%.3f z=%.3f'%best)
# Bereich zulässiger z bei y=0
ok=[iz*0.001 for iz in range(-1000,5000) if max(math.hypot(y,z-iz*0.001) for y,z in H)<=R]
print('zulässig z(Rohrmitte) bei y=0: %.3f .. %.3f'%(ok[0],ok[-1]) if ok else 'kein z passt')
for cz in (0.8, 1.0, 2.0):
    d=sorted(((R-math.hypot(y,z-cz)),y,z) for y,z in H)[:4]
    print('z=%.2f: engste Stellen'%cz,[(round(a,3),b,c) for a,b,c in d])
