"""Step 2: Optimize UV packing for high texel density & 0% overlap, then bake 2K Normal, AO,
and Curvature maps from Pippa_High (1.5M tris) -> Pippa (18k tris) using Cycles GPU via
blender-texture-baking/bake_maps.py.
"""
import json
import os
import sys

import bpy

REPO = r"C:\Users\mketc\OneDrive\Documents\HappinessPig"
SKILLS = os.path.join(REPO, "tools", "blender-skills", "skills")
OUT_DIR = os.path.join(REPO, "assets", "characters", "Pippa")
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

for rel in [
    os.path.join(SKILLS, "blender-retopology-uv", "scripts"),
    os.path.join(SKILLS, "blender-texture-baking", "scripts"),
    os.path.join(SKILLS, "blender-asset-qa", "scripts"),
]:
    if rel not in sys.path:
        sys.path.insert(0, rel)

import uv_pack  # noqa: E402
import texel_density  # noqa: E402
import bake_maps  # noqa: E402
import qa_check  # noqa: E402


def main():
    in_blend = os.path.join(OUT_DIR, "Pippa_step1.blend")
    bpy.ops.wm.open_mainfile(filepath=in_blend)

    lo = bpy.data.objects["Pippa"]
    hi = bpy.data.objects["Pippa_High"]

    # Improve UV packing: angle 66 + CONVEX packing for much higher UV coverage & 0% overlap
    uv_rep = uv_pack.run(objects=["Pippa"], method="smart", angle=66.0, res=2048, margin_px=6, shape="CONVEX")
    print("@@UV_REPACK@@", json.dumps(uv_rep))

    td_rep = texel_density.run(objects=["Pippa"], res=2048)
    print("@@TEXEL_DENSITY@@", json.dumps(td_rep))

    qa_rep = qa_check.run(objects=["Pippa"], profile="roblox")
    print("@@QA_UV@@", json.dumps(qa_rep))

    # Ensure Pippa_High is visible to Cycles ray tracer during selected-to-active bake
    hi.hide_set(False)
    hi.hide_render = False
    lo.hide_set(False)
    lo.hide_render = False

    # Bake 2K Normal, AO, Curvature from 1.5M sculpt -> 18k low poly on RTX 5060 Ti GPU
    bake_rep = bake_maps.run(
        low="Pippa",
        high=["Pippa_High"],
        maps=["normal", "ao", "curvature"],
        res=2048,
        samples=64,
        margin_px=16,
        extrusion=0.008,
        directx=False,
        out=TEX_DIR,
        name="Pippa",
        pack_orm=False,
        device="GPU",
    )
    print("@@BAKE@@", json.dumps(bake_rep))

    # Re-hide high-poly
    hi.hide_set(True)
    hi.hide_render = True

    out_blend = os.path.join(OUT_DIR, "Pippa_step2.blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print("@@SAVED@@", out_blend)


if __name__ == "__main__":
    main()
