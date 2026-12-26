"""Use blender -b --factory-startup --python tools/render_gpu.py"""
import bpy, csv, mathutils, math
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'mechanical'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=10;s.cycles.use_denoising=False;s.render.resolution_x=940;s.render.resolution_y=1050;s.render.resolution_percentage=100
s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA'
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs[1].default_value=.49
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
def mat(name,col,shiny=False,emit=False):
 m=bpy.data.materials.new(name);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 rgb=[(int(col[i:i+2],16)/255)**2.2 for i in [0,2,4]]+[1.]
 bs.inputs['Base Color'].default_value=rgb;bs.inputs['Roughness'].default_value=.24 if shiny else .45
 if emit:
  bs.inputs['Emission Color'].default_value=rgb;bs.inputs['Emission Strength'].default_value=1.15
 return m
for r in csv.DictReader((p/'parts.csv').open()):
 name=r['name'];bpy.ops.wm.stl_import(filepath=str(p/'preview'/(name+'.stl')),global_scale=.01)
 o=bpy.context.object;o.name=name;o.hide_render=r['group'].startswith(('rig','rotor','glowarm'))
 o.data.materials.append(mat(name,r['hex'],name.startswith(("H","LCD","T","D_Eye","D_Nose","D_Headset")),r['group'].startswith('glow') or any(k in name for k in ['Eye_L3','Eye_R3','Mark','Light','Coin','LED'])))
 mod=o.modifiers.new('Softened edges for visualization','BEVEL');mod.width=.008;mod.segments=3;mod.harden_normals=True
 if name.startswith('D_'):
  for poly in o.data.polygons: poly.use_smooth=True
 o.modifiers.new('Normals','WEIGHTED_NORMAL')
def aim(o):
 o.rotation_euler=(mathutils.Vector((0,0,4.65))-o.location).to_track_quat('-Z','Y').to_euler()
for pos,power,size in [((-7,-9,13),1750,7),((7,-8,8),1180,6),((2,8,11),2100,5)]:
 bpy.ops.object.light_add(type='AREA',location=pos);l=bpy.context.object;l.data.energy=power;l.data.shape='DISK';l.data.size=size;aim(l)
bpy.ops.object.camera_add(location=(4,-11,5.5));cam=bpy.context.object;aim(cam);cam.data.type='ORTHO';cam.data.ortho_scale=12.7;s.camera=cam

cam.location=(11, -21, 14)
cam.data.ortho_scale=17
cam.rotation_euler=(mathutils.Vector((0,0,5.1))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.filepath=str(p/'Hero.png')
bpy.ops.render.render(write_still=True)

for o in s.objects:o.hide_render=False
cam.data.ortho_scale=46
cam.location=(12,-48,32)
cam.rotation_euler=(mathutils.Vector((0,0,5.6))-cam.location).to_track_quat('-Z','Y').to_euler()
s.render.resolution_x=1400
s.render.resolution_y=980
s.render.filepath=str(p/'Flight.png')
bpy.ops.render.render(write_still=True)
