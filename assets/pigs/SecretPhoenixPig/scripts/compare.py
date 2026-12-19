import bpy as B, numpy as np
from pathlib import Path
root=Path(B.data.filepath).parent/'Preview'
W=Path(__file__).resolve().parent
def read(name,scale=0):
    im=B.data.images.load(str(root/(name+'.png')),check_existing=False)
    if scale:im.scale(scale,scale)
    w,h=im.size
    pixels=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(pixels)
    B.data.images.remove(im)
    return pixels.reshape((h,w,4))
def write(pixels,path):
    h,w,_=pixels.shape
    im=B.data.images.new('Contact sheet',width=w,height=h,alpha=False)
    im.colorspace_settings.name='sRGB'
    im.pixels.foreach_set(pixels.ravel())
    im.filepath_raw=str(path)
    im.file_format='PNG'
    im.save()
    B.data.images.remove(im)
before=read('BeforeFace')
after=read('Detail')
assert before.shape==after.shape
write(np.hstack((before,after)),root/'FaceComparison.png')
left,right=read('Current'),read('Studio')
assert left.shape==right.shape
spacer=np.zeros_like(left[:,:9])
spacer[:]=[.086,.068,.066,1]
write(np.hstack((left,spacer,right)),root/'Comparison.png')
write(np.hstack([read('BeforeCoat'),spacer,right]),root/'BodyComparison.png')
write(np.hstack([read('BeforeRearSolid'),np.zeros((1920,9,4),dtype=np.float32),read('RearSolid')]),root/'RearComparison.png')
write(np.hstack([read('Current',434),read('Studio',434),read('Reveal',434)]),W/'Check.png')
write(read('Detail',600),W/'Close.png')
