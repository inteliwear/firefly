import FreeCAD as A,Part
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'hardware/carrier-cr2032/models'
# Mechanical envelope based on MYOUNG MY-2032-08 drawing, not a precision stamping model.
pts=[(-3.6,-10.55),(3.6,-10.55),(7.6,-6.55),(7.6,6.55),(3.6,10.55),(-3.6,10.55),(-7.6,6.55),(-7.6,-6.55)]
wire=Part.makePolygon([A.Vector(x,y,4.15) for x,y in pts+[pts[0]]]);shape=Part.Face(wire).extrude(A.Vector(0,0,.25))
for sign in [-1,1]:
 y=10.3 if sign==1 else -10.55
 shape=shape.fuse(Part.makeBox(5, .25,4.15,A.Vector(-2.5,y,0)))
 y=10.3 if sign==1 else -11.4
 shape=shape.fuse(Part.makeBox(5,1.1,.25,A.Vector(-2.5,y,0)))
# Openings for the two spring fingers.
for y in [-5.6,5.6]:shape=shape.cut(Part.makeCylinder(1.7,.5,A.Vector(0,y,3.85)))
shape.exportStep(str(out/'MY-2032-08-envelope.step'))
Part.makeBox(1,1,.4,A.Vector(-.5,-.5,.02)).exportStep(str(out/'TPS7A02.step'))

# Dark package body for KiCad review rendering (VRML units are 0.1 inch).
(out/'TPS7A02.wrl').write_text('#VRML V2.0 utf8\nTransform { translation 0 0 0.086614 children [ Shape { appearance Appearance { material Material { diffuseColor 0.06 0.06 0.065 } } geometry Box { size 0.393701 0.393701 0.157480 } } ] }\n')
