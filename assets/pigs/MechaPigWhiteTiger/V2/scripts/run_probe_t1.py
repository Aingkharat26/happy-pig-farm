TA = 1.0


def FLAG(lo, hi):
    cx = (lo[0] + hi[0]) / 2
    return abs(cx) > 0.28 or hi[2] < 0.03 or lo[1] < -0.95 or hi[1] > 1.4


exec(open(r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts\v2_probe.py", encoding='utf-8').read())
