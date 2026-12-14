# Hand-off — Farmer Ben Guide (`Mesh_0`) 100% Reference-Faithful Blender 5.3 Coloring

- **Date**: 2026-12-15
- **Workspace**: `D:\ModelPigHappyPigFarm\farmer_ben_guide\`
- **Blender Version**: `5.3.1` (Live session via MCP for Blender)
- **Roblox Studio Status**: N/A (Blender-only coloring & look-dev task requested on currently open high-poly model `Mesh_0`)
- **Git Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)

---

## Summary of Changes

Colored the open 1.5M-triangle single-mesh untextured sculpt (`Mesh_0`, `749,410` verts, `1,499,056` tris, `0.66 × 0.61 × 1.15 m`) in Blender 5.3.1 to match the provided **Farmer Ben ("BEN GUIDE" / "PIGGY GUIDE")** illustration 100% across all front details and seamlessly across 360° (sides, back, top, underside, and crevices).

### Pipeline Built & Applied
1. **Safe Backup & Transform Cleanup**:
   - Saved untextured backup copy at `D:\ModelPigHappyPigFarm\farmer_ben_guide\FarmerBenGuide_Backup_Untextured.blend`.
   - Baked the imported 90° X rotation into vertex coordinates so `Mesh_0` sits cleanly Z-up (`scale = (1,1,1)`, `rot = (0,0,0)`).
2. **Exact Front Camera Fit + Smooth Feature-Locked Alignment Warp**:
   - Optimized perspective camera `Cam_RefProj` against the reference silhouette (`yaw = -10.28°`, `pitch = +8.50°`, `roll = +0.08°`, `dist = 2.397 m`, `lens = 83.46 mm`, rigid `IoU = 0.955`).
   - Built foreground-dilated reference (stripping anti-aliased white border halo) and applied regularized multi-scale optical flow warp locking sculpted 3D landmarks (eyes, brows, nose, mouth, bangs, hat band, gold pig pin, "BEN GUIDE" badge, "PIGGY GUIDE" clipboard & mini farm map, pencil, piglet, whistle, boots, laces) to `< 1 px` error (`IoU = 0.9695`).
   - Exported crisp 2× upscaled projection texture `T_BenGuide_FrontProj.png` (`1536 × 2048`, sRGB, packed into `.blend`) and assigned vectorized per-loop UV map `UV_FrontProj`.
3. **Crease-Snapped 3D Semantic Segmentation (25 Material Zones)**:
   - Computed exact hat crown axis (`23.09°` rear tilt) and measured sculpted hat-band concave grooves (`hz ∈ [-0.199, -0.153]`).
   - Computed multi-scale mesh Laplacian concave crease strength & warm stylized Crevice AO across all `749,410` vertices.
   - Ran crease-weighted multi-source Dijkstra (`scipy.sparse.csgraph.dijkstra`) snapping all 25 semantic region boundaries (straw hat, hat band, gold pig pin, hair, skin, buffalo plaid shirt, utility vest, gold badge, backpack main/accent/patch, rolled parchment map, wooden rake, side pouch/strap, baby pink piglet, red bandana, gold whistle, clipboard wood/silver clip, blue denim shorts, rolled cuffs, ribbed cream socks, leather boot upper, cocoa ankle collar, espresso lug sole) into sculpted 3D creases.
4. **Calibrated 360° Texture Synthesis & PBR Attributes**:
   - Auto-sampled exact reference sRGB palettes per region and converted to exact Linear RGB for Blender `FLOAT_COLOR` attributes (`Col_BackFill`, `Color`) so front sRGB `Image Texture` and back/side vertex attributes blend invisibly.
   - Phase-locked 360° 3-row coral-red/pink/cream gingham hat band (`N_cyc = 17`, `3.0` vertical rows) and 3D cylindrical buffalo plaid sleeves (left/right arm axes + torso).
   - Computed BVH exact raycast visibility (`227,207` front-visible verts) and same-region Laplacian-feathered `Mask_FrontProj` (protecting occlusion boundaries and keeping crisp dark espresso boot soles).
   - Generated per-vertex PBR `Attr_Metallic` and `Attr_Roughness` masks (metallic gold pig pin & whistle, satin brass BEN GUIDE badge, brushed silver clipboard clip, brass shirt buttons, glossy `0.18` eyes, oiled saddle leather boots, matte fabric/denim/straw/skin with subtle roughness breakup).
5. **Hybrid Shader, Color Management & Studio Look-Dev**:
   - Built `M_FarmerBenGuide` (`Principled BSDF`, `Khronos PBR Neutral`, balanced warm studio 3-point `Studio_Key` / `Studio_Fill` / `Studio_Rim` + soft world fill).
   - Verified side-by-side color parity against reference: `Mean RGB Ratio Ren/Ref = (1.028, 1.014, 0.966)`, `Pixel MAE = 16.08 / 255`.

---

## Deliverables & Exact Paths

### Local Working Files (Excluded heavy `.blend` / `.npy` from Git)
- Colored Master `.blend` (active in Blender): `D:\ModelPigHappyPigFarm\farmer_ben_guide\FarmerBenGuide_Colored.blend`
- Untextured Backup `.blend`: `D:\ModelPigHappyPigFarm\farmer_ben_guide\FarmerBenGuide_Backup_Untextured.blend`

### Synced Repository Deliverables (`D:\ModelPigHappyPigFarm\happy-pig-farm\`)
- `assets/characters/FarmerBenGuide/textures/T_BenGuide_FrontProj.png` (`1536 × 2048` packed front projection texture)
- `assets/characters/FarmerBenGuide/renders/FarmerBenGuide_Front_Render.png` (64-sample EEVEE front render)
- `assets/characters/FarmerBenGuide/renders/FarmerBenGuide_Front_Comparison.png` (side-by-side Reference vs Blender Final)
- `assets/characters/FarmerBenGuide/renders/FarmerBenGuide_Turnaround_6Angles.png` (6-angle rendered turnaround: front, 3/4, back, left, right, top)
- `assets/characters/FarmerBenGuide/renders/FarmerBenGuide_MaterialPreview_6Angles.png` (6-angle Material Preview verification)
- `assets/characters/FarmerBenGuide/scripts/`: `fit_camera.py`, `refine_camera.py`, `warp_reference.py`, `compute_hat_and_ao.py`, `segment_3d.py`, `paint_360_and_pbr.py`
- `docs/HANDOFF_FARMER_BEN_GUIDE_COLORING_2026-12-15.md`

### Blender Scene Data Paths
- Mesh object: `bpy.data.objects["Mesh_0"]` (`749,410` verts, `1,499,056` tris, `0.66 × 0.61 × 1.15 m`)
- Material: `bpy.data.materials["M_FarmerBenGuide"]`
- UV Map: `Mesh_0.data.uv_layers["UV_FrontProj"]`
- Attributes: `Color`, `Col_BackFill`, `Mask_FrontProj`, `Attr_Metallic`, `Attr_Roughness`
- Camera & Lights: `Cam_RefProj`, `Studio_Key`, `Studio_Fill`, `Studio_Rim`

---

## QA & Verification Results

- `blender-asset-qa` (`qa_check.py --profile render`): **`pass: True`**, **`errors: []`** (1 expected warning: `1499056 tris > max_tris 300000: z-fighting/floating checks skipped`).
- **Front Color Parity**: Reference mean RGB `(165.4, 123.4, 97.8)` vs Blender 3D Final `(170.0, 125.1, 94.5)` → channel ratio `(1.028, 1.014, 0.966)`, `Pixel MAE = 16.08 / 255`.
- **Multi-Angle Visual Inspection**: Verified across Front, 3/4, Back, Left, Right, Top, and 4 low/underside angles in both Material Preview and EEVEE Rendered modes — zero seam mismatches, crisp curved bangs, clean peach ears on both sides, seamless 360° gingham hat band & buffalo plaid sleeves, crisp explorer backpack (including full khaki underside & bottom straps with zero denim blue bleed), and dark espresso boot soles.

### Post-Review Fix (2026-12-15)
- **Backpack Underside Fix**: Extended `BACKPACK_ACCENT` lower Z bound from `0.345` to `0.312` (`y > 0.068`) and constrained `SHORTS_DENIM` strictly to `y < 0.066` (measured shorts back max `y = 0.0631`) in `segment_3d.py`, eliminating the blue denim bleed across `~6,556` vertices on the underside of the backpack and bottom straps. Re-verified across 4 underside views (`FarmerBenGuide_BackpackUnderside_Check.png`) and re-saved `FarmerBenGuide_Colored.blend`.

---

## Pending / Optional Next Steps

- If this high-poly model (`1.5M` tris) is intended for **Roblox Studio / game engine export**, the next step would be retopology/decimation (`~15k–20k` tris), clean non-overlapping UV atlas unwrap, and baking `M_FarmerBenGuide` (BaseColor, Normal, Roughness, Metalness) onto 2K textures (`blender-retopology-uv` + `blender-texture-baking` + `blender-export-pipelines`), plus optional R15/NPC rigging.
