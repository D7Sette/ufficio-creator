import bpy, sys, os, math
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(__file__),"out","ufficio.blend"))
SC=bpy.context.scene
# hide office
for o in bpy.data.objects:
    if not (o.name.startswith("char_") or any(o.name.startswith(k+"_") for k in ["dir","str","scr","mon","col","aud","cop","seo","cpy","sho","dis","ana","spo","tu"])): o.hide_render=True
ks=[o for o in bpy.data.objects if o.name.startswith("char_")]
for i,o in enumerate(sorted(ks,key=lambda o:o.name)):
    o.location=((i%7)*0.85-2.6, (i//7)*1.3, 0)
def area(name, loc, size, energy, rot=(0,0,0)):
    ld=bpy.data.lights.new(name,"AREA"); ld.size=size; ld.energy=energy
    lo=bpy.data.objects.new(name,ld); lo.location=loc; lo.rotation_euler=rot; SC.collection.objects.link(lo)
    d=Vector((0,0.6,0.7))-Vector(loc); lo.rotation_euler=d.to_track_quat("-Z","Y").to_euler()
area("k",(-3,-5,5),5,1500); area("f",(4,-4,3),4,600); area("r",(0,6,4),4,500)
bpy.ops.mesh.primitive_plane_add(size=30); p=bpy.context.active_object
m=bpy.data.materials.new("g"); m.use_nodes=True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(0.05,0.05,0.07,1); p.data.materials.append(m)
cd=bpy.data.cameras.new("c"); cam=bpy.data.objects.new("c",cd); SC.collection.objects.link(cam)
cam.location=(0,-7.5,2.6); cam.rotation_euler=(Vector((0,0.6,0.75))-cam.location).to_track_quat("-Z","Y").to_euler(); cd.lens=50
SC.camera=cam; SC.render.engine="CYCLES"; SC.cycles.samples=16; SC.cycles.use_denoising=True
SC.render.resolution_x,SC.render.resolution_y=1200,600; SC.render.filepath=os.path.join(os.path.dirname(__file__),"out","chars.png")
SC.view_settings.view_transform="AgX"
bpy.ops.render.render(write_still=True)
