# Blender workspace

Background Blender automation for Sakhi Sukoon. Uses standalone Blender 5.3 at
`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` (override with
`$env:BLENDER_EXE` or `-BlenderExe`). The Microsoft Store install is refused.

## Layout

| Folder              | Contents                                                |
| ------------------- | ------------------------------------------------------- |
| `references/`       | Source images. Read-only: never written by the pipeline |
| `models/`           | `.blend` and `.glb` files                               |
| `renders/`          | PNG previews                                            |
| `scripts/`          | PowerShell runner and Python entry points               |
| `scripts/pipeline/` | Reusable `bpy` helpers                                  |
| `scripts/builders/` | One module per scene, each with a `build()` function    |
| `logs/`             | One log per run (git-ignored)                           |

## Commands (from the project root)

```powershell
$run = '.\blender-assets\scripts\run-blender.ps1'

# Build a scene and save it as models\my_model.blend
& $run save_blend.py --builder my_builder --name my_model

# Render previews to renders\my_model_front.png, ..._top.png, ...
& $run render_preview.py --source my_model --view front side top iso

# Export to models\my_model.glb
& $run export_glb.py --source my_model

# Check the whole pipeline (rewrites only the pipeline_verify* files)
.\blender-assets\scripts\verify-pipeline.ps1
```

Add `--help` after a script name to list its options. `--source` and `--builder`
are interchangeable for rendering and export.

## Rules

- Outputs are plain file names; the folder is chosen by the script.
- Existing files are not replaced without `--overwrite`. Overwriting a `.blend`
  keeps the previous version as `.blend1`.
- The runner hashes `references/` before and after each run and exits with code
  3 if anything changed. This detects changes by custom scripts; it cannot
  prevent them.
- Product artwork must come from the supplied images. Do not invent labels,
  logos or packaging designs.

## Notes

- Scripts run with `--factory-startup`, so personal Blender settings are ignored.
- `--view camera` uses the scene camera. `front`, `side` (+X side) and `top` are
  orthographic; `iso` is perspective. Front means looking along +Y.
- A scene without lights or a world gets temporary ones for the preview only.
- Blender's default AgX view transform shifts colours. When matching brand
  colours, set the view transform to Standard in the builder.
- GLB export includes renderable objects only, without cameras or lights.
  Units are metres. Use shader node inputs for material colours.
- `test_connection.py` is the original connection test. Running it replaces the
  `connection_test` files.

## Sakhi Sukoon gift box (website 3D reveal)

```powershell
# 1. Cut textures from references\ into textures\ (system Python + Pillow)
python -I blender-assets\scripts\prepare_textures.py
# 2. Build the model + 300-frame animation
& $run save_blend.py --builder sakhi_box --name sakhi_box --overwrite
# 3. Check product clearances, render previews (one per product + key frames)
& $run check_animation.py --source sakhi_box
& $run render_products.py --source sakhi_box --overwrite
& $run render_frames.py --source sakhi_box --frames 1 110 185 300 --overwrite
# 4. Export the WEB collection (camera rig + one merged clip) and publish it
& $run export_web_glb.py --source sakhi_box --overwrite
Copy-Item blender-assets\models\sakhi_box.glb public\models\sakhi-box.glb
```

The website (`src/components/three/BoxReveal.tsx`) scrubs the clip by scroll and
reads the `CamRig_Eye` / `CamRig_Target` nodes for the camera. Keep those names,
and the `Tissue_Paper` material name, if the builder changes.

Products are modelled from the photographs in `references/` (cookie, cute_socks,
cute_stickers, dark_chocolate_sachet_inside_box, gift_card2, pads, plushies,
roll_on_wax, scented_candles2, scrunchies). Printed surfaces (card, sachet, pad
wrapper, stickers, device label) are cut from those photos by
`prepare_textures.py`; the sachet's third-party wordmark is painted out. After
changing a photo, re-run steps 1-4 and copy the stills:
`renders/sakhi_box_f001.png` -> `public/images/box-reveal/poster.webp`,
`renders/sakhi_box_f300.png` -> `hero.webp`.

## Realism pass (`sakhi_box_realistic`)

A look-only layer on top of `sakhi_box`: materials, studio lights and render
settings. Geometry, names, hierarchy, camera path and keyframes are untouched.

```powershell
python -I blender-assets\scripts\prepare_realism_textures.py   # textures\realism
& $run enhance_realism.py --source sakhi_box --name sakhi_box_realistic --overwrite
& $run export_web_glb.py --source sakhi_box_realistic --overwrite
```

- Re-run it after rebuilding `sakhi_box`; the builder knows nothing about it.
- Renders use Cycles and the Khronos PBR Neutral view (the site's tone mapping).
- The satin materials hold an empty `glTF Material Output` group. It keeps a
  Blender-only glow out of the GLB; after exporting, no material may contain
  `emissiveFactor`.
- Originals from before the pass: `backups/2026-12-15_before-realism`.
