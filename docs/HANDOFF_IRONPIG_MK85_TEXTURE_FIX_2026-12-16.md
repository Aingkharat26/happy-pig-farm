# Hand-off Log — IronPig_Base & IronPig_MK85 Texture & Material Repair

- **Date**: 2026-12-16
- **Project**: Happy Pig Farm (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Blender Version**: Blender 5.3.1
- **Status**: Texture & material conflict repaired directly in live Blender; saved as `IronPig_MK85_Texture_Fixed.blend` (non-destructive).

---

## 1. Root Cause Found
- Both `C:\Users\DarkRecon\Downloads\IronPig_Base.fbx` and `C:\Users\DarkRecon\Downloads\IronPig_MK85.fbx` exported embedded `.fbm` textures using identical filenames (`output.fbm/texture_pbr_20250901.png`, `_roughness.png`, `_metallic.png`, `_normal.png`).
- When ` IronPig_MK85` was imported after `IronPig_Base`, Blender's FBX importer collided on the shared image datablock names/paths and overwrote `texture_pbr_20250901*.png` with MK85's red/gold/cyan armor textures, causing `IronPig_Base` (`Material.009`) to display MK85 armor colors.

## 2. Repairs Performed
1. **Separated & Renamed `IronPig_MK85` Materials & Images** (` IronPig_MK85`, mesh `Mesh_0.003`, UV `UVMap`):
   - `MAT_IronPig_MK85` (`users=1`)
   - `TEX_IronPig_MK85_BaseColor` (`4096×4096`, `sRGB`, packed)
   - `TEX_IronPig_MK85_Normal` (`4096×4096`, `Non-Color`, packed)
   - `TEX_IronPig_MK85_Roughness` (`4096×4096`, `Non-Color`, packed)
   - `TEX_IronPig_MK85_Metallic` (`4096×4096`, `Non-Color`, packed)
2. **Recovered Original 4K Pink Pig Textures & Repaired `IronPig_Base`** (`IronPig_Base`, mesh `Mesh_0.008`, UV `UVMap`, geometry & UVs untouched):
   - Recovered original 4K PBR maps directly from `C:\Users\DarkRecon\Downloads\IronPig_Base.fbx` into temporary collection and cleaned up temporary objects/meshes/materials.
   - Created independent `MAT_IronPig_Base` (`users=1`) wired to:
     - `TEX_IronPig_Base_BaseColor` (`4096×4096`, `sRGB`, packed)
     - `TEX_IronPig_Base_Normal` (`4096×4096`, `Non-Color`, packed)
     - `TEX_IronPig_Base_Roughness` (`4096×4096`, `Non-Color`, packed)
     - `TEX_IronPig_Base_Metallic` (`4096×4096`, `Non-Color`, packed)
3. **Visual & Shading Verification**:
   - Switched 3D Viewport shading to **Material Preview** (`MATERIAL`).
   - Verified side-by-side render: `IronPig_Base` renders as the pink low-poly pig with cyan chest Arc Reactor; ` IronPig_MK85` retains full red/gold MK85 armor with cyan energy details.

## 3. Deliverables
- **Local Repaired Blend**: `D:\ModelPigHappyPigFarm\IronPigMK85_TextureRepair\IronPig_MK85_Texture_Fixed.blend`
- **Verification Render (Synced to Git)**: `assets/pigs/IronPigMK85/renders/IronPig_MK85_Texture_Fixed_Verify.png`
