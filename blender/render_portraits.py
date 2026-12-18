import bpy, os, math, sys
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(H,"out","ufficio.blend"))
SC=bpy.context.scene
ids=["dir","str","scr","mon","col","aud","cop","seo","cpy","sho","dis","ana","spo","tu"]
for o in bpy.data.objects:
    o.hide_render = not any(o.name==f"char_{k}" or o.name.startswith(k+"_") for k in ids)
def area(name, loc, size, energy, tgt):
    ld=bpy.data.lights.new(name,"AREA"); ld.size=size; ld.energy=energy
    lo=bpy.data.objects.new(name,ld); lo.location=loc; SC.collection.objects.link(lo)
    lo.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat("-Z","Y").to_euler(); return lo
cd=bpy.data.cameras.new("c"); cam=bpy.data.objects.new("c",cd); SC.collection.objects.link(cam); SC.camera=cam; cd.lens=85
SC.render.engine="CYCLES"; SC.cycles.samples=24; SC.cycles.use_denoising=True
SC.render.resolution_x=SC.render.resolution_y=256; SC.render.film_transparent=True
SC.view_settings.view_transform="AgX"
os.makedirs(os.path.join(H,"out","ritratti"),exist_ok=True)
for k in ids:
    for o in bpy.data.objects:
        if o.name.startswith("char_"): o.hide_render = o.name!=f"char_{k}"
    root=bpy.data.objects[f"char_{k}"]
    for c in root.children_recursive: c.hide_render = False
    others=[o for o in bpy.data.objects if any(o.name.startswith(j+"_") for j in ids if j!=k) and not o.name.startswith(k+"_")]
    for o in others: o.hide_render=True
    root.location=(0,0,0); bpy.context.view_layer.update()
    head=bpy.data.objects[f"{k}_head"].matrix_world.translation + Vector((0,0,0.2))
    cam.location=head+Vector((0.55,-2.6,0.25)); cam.rotation_euler=(head-cam.location).to_track_quat("-Z","Y").to_euler()
    lights=[area("k",tuple(head+Vector((-1.5,-2,1.5))),2,180,head),area("r",tuple(head+Vector((1.6,1.2,1))),1.5,120,head),area("f",tuple(head+Vector((1.5,-2,-0.3))),2,60,head)]
    SC.render.filepath=os.path.join(H,"out","ritratti",f"{k}.png"); bpy.ops.render.render(write_still=True)
    for l in lights: bpy.data.objects.remove(l)
print("ritratti ok")
