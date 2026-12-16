# Hand-off Log — IronPig_MK85 Wing Blades & Dorsal Spine 4K Texture Color Repaint

- **Date**: 2026-12-16
- **Project**: Happy Pig Farm (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Blender Version**: Blender 5.3.1
- **Target Object**: `' IronPig_MK85'` (`Mesh_0.003`, `250,000` verts / `500,000` polys, `UVMap`)
- **Status**: Complete & Visually Verified across Top, Side Left, Back, Side Right, Wings Close-up, and Side-by-Side views. Saved non-destructively as `IronPig_MK85_ColorRepaired.blend`.

---

## 1. Visual Defects Repaired (Comparing Model vs 4 Reference Turnaround Views)
1. **All 6 Back Wing Blades (`L1/L2/L3`, `R1/R2/R3`)**:
   - **Before**: Root/base arms (`t = 0.00..0.46`) were incorrectly baked pale baby-blue/gray; upper outer blade spines were washed-out salmon-pink with light-blue bleeding across the top facets.
   - **After**:
     - **Base / Root Arms (`t = 0.00..~0.46`)**: Repainted to **Rich Metallic Stark Gold** (`#F5A419`, `Metallic = 0.52`, `Roughness = 0.33`) matching `IronPig_MK85`'s own healthy helmet & shoulder gold while preserving all original 4K dark hexagonal panel seams and AO creases.
     - **Upper / Outer Blade Housings & Sharp Tips (`t = ~0.46..1.00`)**: Repainted to **Deep Metallic Crimson Red** (`#A70214`, `Metallic = 0.50`, `Roughness = 0.36`) matching the torso flanks & helmet crown, with crisp beveled armor transitions.
     - **Lower / Underside Plasma Energy Bevels (`t = ~0.49..0.955`)**: Repainted to **Vivid Electric Plasma Cyan** (`#0099FF` electric rim → `#73F1FF` glowing core, `Metallic = 0.00`, `Roughness = 0.12`) with razor-straight geometric bevel lines framed inside a dark metallic slot.
2. **Central Dorsal Back Spine & Rear Thruster Cowl**:
   - **Before**: Entire central spine between the wing roots and hexagonal thruster frame above the tail were dull flat gray.
   - **After**:
     - **Upper Neck Collar Notch (`Y ∈ [0.044, 0.082]`)**: Sleek **Metallic Titanium Silver** (`Metallic = 0.56`, `Roughness = 0.32`).
     - **Upper Dorsal Shield (`Y ∈ [0.082, 0.150]`)**: **Rich Metallic Stark Gold** chevron plate between `L1/R1`.
     - **Mid Dorsal Armor Spine (`Y ∈ [0.150, 0.226]`)**: **Deep Metallic Crimson Red** segmented spine between `L2/R2` & `L3/R3`.
     - **Rear Hexagonal Thruster Cowl (`Y ∈ [0.226, 0.378]`)**: **Rich Metallic Stark Gold** hexagonal collar cleanly framing a symmetric **Vivid Electric Cyan** horizontal glowing thruster vent directly above the pink curly tail.
3. **Shader & Non-Destructive Integrity**:
   - Wired clean procedural **Cyan Energy Emission** branch into `MAT_IronPig_MK85` (driven strictly by saturated cyan energy pixels from `TEX_IronPig_MK85_BaseColor`, `Emission Strength = 1.65`, electric cyan tint) so Arc Reactor, helmet eyes, cheek/hip vents, rear thruster, and all 6 wing plasma edges emit cohesive cyan glow.
   - Untouched pixels (face, eyes, snout, pink ears, helmet, chest, shoulders, flanks, legs, hooves, curly tail) remain **bit-for-bit identical** to original `backup_mk85_tex`.
   - `IronPig_Base` (`MAT_IronPig_Base` + 4K packed `TEX_IronPig_Base_*`) remains **100% untouched**.
   - Geometry (`Mesh_0.003`), UV coordinates (`UVMap`), and color-space settings (`BaseColor: sRGB`; `Normal/Roughness/Metallic: Non-Color`) verified intact; all 8 4K textures packed.

---

## 2. Method Summary
- Automated 3D-to-4K UV surgical repaint via `repaint_mk85_colors.py`:
  - Isolated all 6 wing blades (`L1..R3`) via connected-component + bounded root-socket BFS and computed canonical smooth local frames `(axis, up0, out0)` per blade.
  - Baked per-vertex zone weights cleanly to 4096×4096 UV space via 1-sample Cycles `EMIT` bake (`margin = 16px`, `EXTEND`) with temporary attributes removed immediately afterward (`Remaining color_attributes: []`).
  - Composited 4K `BaseColor`, `Metallic`, and `Roughness` in NumPy (`4,299,583` pixels updated) with local high-pass AO crease preservation so original 4K dark panel grooves stay razor-sharp.

---

## 3. Deliverables & File Paths
- **Local Repaired Blend (Live in Blender)**: `D:\ModelPigHappyPigFarm\IronPigMK85_TextureRepair\IronPig_MK85_ColorRepaired.blend`
- **Local Untouched Texture Backup**: `D:\ModelPigHappyPigFarm\IronPigMK85_TextureRepair\backup_mk85_tex\`
- **Local Repaired 4K PBR PNGs**: `D:\ModelPigHappyPigFarm\IronPigMK85_TextureRepair\repaired_tex\`
- **Synced to Git (`happy-pig-farm`, branch `DrNeet-DEV`)**:
  - `assets/pigs/IronPigMK85/scripts/repaint_mk85_colors.py`
  - `assets/pigs/IronPigMK85/renders/IronPig_MK85_ColorRepaired_Top.png`
  - `assets/pigs/IronPigMK85/renders/IronPig_MK85_ColorRepaired_SideLeft.png`
  - `assets/pigs/IronPigMK85/renders/IronPig_MK85_ColorRepaired_Back.png`
  - `assets/pigs/IronPigMK85/renders/IronPig_MK85_ColorRepaired_SideRight.png`
  - `assets/pigs/IronPigMK85/renders/IronPig_MK85_ColorRepaired_WingsCloseUp.png`
  - `assets/pigs/IronPigMK85/renders/IronPig_MK85_ColorRepaired_SideBySide.png`
  - `docs/HANDOFF_IRONPIG_MK85_COLOR_REPAINT_2026-12-16.md`

---

## 4. Pending Next Steps
- Ready for rigging, transformation animation (`IronPig_Base` → `IronPig_MK85`), VFX, and Roblox Studio integration when requested.
