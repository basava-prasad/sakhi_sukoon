"""Neutral test geometry for verifying the pipeline. NOT a product model.

A builder is any module in this folder with a build() function. It receives an
empty scene and fills it using bpy.
"""

import bpy

OBJECT_NAME = "PipelineFixture"
MATERIAL_NAME = "PipelineFixture_Material"
BASE_COLOR = (0.8, 0.05, 0.4, 1.0)
RADIUS = 0.5
HEIGHT = 1.6  # taller than wide, so an up-axis mix-up in export is detectable
CYLINDER_SIDES = 32


def build():
    bpy.ops.mesh.primitive_cylinder_add(vertices=CYLINDER_SIDES, radius=RADIUS, depth=HEIGHT)
    obj = bpy.context.object
    obj.name = OBJECT_NAME

    # A modifier, so verification can confirm modifiers are applied on export.
    bevel = obj.modifiers.new("Bevel", "BEVEL")
    bevel.width = 0.08
    bevel.segments = 3

    material = bpy.data.materials.new(MATERIAL_NAME)
    material.diffuse_color = BASE_COLOR  # viewport colour
    # Renders and GLB export read the shader node, not diffuse_color.
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = BASE_COLOR
    obj.data.materials.append(material)
