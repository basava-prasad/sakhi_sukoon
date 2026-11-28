import bpy
from pathlib import Path
import math

output = Path(__file__).resolve().parents[1]
output.mkdir(parents=True, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

bpy.ops.mesh.primitive_cube_add(size=2)
cube = bpy.context.object
cube.name = "SakhiSukoon_Connection_Test"

material = bpy.data.materials.new("Test_Pink_Material")
material.diffuse_color = (0.85, 0.25, 0.48, 1)
cube.data.materials.append(material)

bpy.ops.object.camera_add(location=(4, -6, 4))
camera = bpy.context.object
direction = -camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
bpy.context.scene.camera = camera

bpy.ops.object.light_add(type="AREA", location=(1, -4, 5))
light = bpy.context.object
light.data.energy = 700
light.data.shape = "DISK"
light.data.size = 5

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(output / "renders" / "connection_test.png")

bpy.ops.wm.save_as_mainfile(filepath=str(output / "models" / "connection_test.blend"))
bpy.ops.render.render(write_still=True)

print("SAKHI SUKOON BLENDER TEST SUCCESSFUL")

