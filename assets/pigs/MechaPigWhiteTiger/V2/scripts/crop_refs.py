"""Crop the individual orthographic views out of the reference sheets (system Python + PIL)."""
from PIL import Image
import os

REF = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\reference"
src = Image.open(os.path.join(REF, "Ref02_Turnaround_Blueprint.png")).convert("RGB")
crops = {
    "Ref02_Pig_Front": (40, 505, 250, 700),
    "Ref02_Pig_Side": (258, 505, 565, 700),
    "Ref02_Pig_Back": (572, 505, 785, 700),
    "Ref02_Pig_Top": (792, 505, 1120, 700),
    "Ref02_Pig_34": (1128, 505, 1420, 700),
    "Ref02_Tiger_Front": (36, 770, 206, 1020),
    "Ref02_Tiger_Side": (212, 770, 592, 1020),
    "Ref02_Tiger_Back": (597, 770, 762, 1020),
    "Ref02_Tiger_Top": (767, 770, 1120, 1020),
    "Ref02_Tiger_34": (1128, 770, 1420, 1020),
    "Ref02_Pig_Hero": (40, 85, 345, 425),
    "Ref02_Mid_Transform": (440, 50, 930, 425),
    "Ref02_Tiger_Hero": (960, 50, 1420, 425),
}
for name, box in crops.items():
    im = src.crop(box)
    im.save(os.path.join(REF, name + ".png"))
    print(name, im.size)
