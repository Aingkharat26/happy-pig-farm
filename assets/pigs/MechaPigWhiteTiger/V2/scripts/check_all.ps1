param([string]$Tag = "r3")
# rebuild live, render full + close-up checks, compose comparison strips
$V = "D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
$S = "$V\scripts"
$L = "D:\ModelPigHappyPigFarm\P025_SleighPig\scripts\blender_live.py"
$C = "$V\renders\checks"
$R = "$V\reference"
python $L "$S\v2_build.py" | Select-Object -Last 3
$tmp = "$S\_run_tag.py"
[IO.File]::WriteAllText($tmp, "TAG='$Tag'`nexec(open(r'$S\v2_check_round.py', encoding='utf-8').read())`n", (New-Object Text.UTF8Encoding $false))
python $L $tmp
$cu = [IO.File]::ReadAllText("$S\run_cu_head.py").Replace("TAG = 'cu2'", "TAG = 'cu_$Tag'")
[IO.File]::WriteAllText($tmp, $cu, (New-Object Text.UTF8Encoding $false))
python $L $tmp
python "$S\compare.py" "$C\cmp_${Tag}_pig.png" 400 "pig hero=$C\${Tag}_pig_hero.png" "side=$C\${Tag}_pig_side.png" "front=$C\${Tag}_pig_front.png" "ref=$R\Ref02_Pig_Hero.png"
python "$S\compare.py" "$C\cmp_${Tag}_tiger.png" 400 "tiger hero=$C\${Tag}_tiger_hero.png" "side=$C\${Tag}_tiger_side.png" "front=$C\${Tag}_tiger_front.png" "ref=$R\Ref02_Tiger_Hero.png"
python "$S\compare.py" "$C\cmp_${Tag}_cu.png" 330 "tiger 34=$C\cu_${Tag}_tiger_head_34.png" "side=$C\cu_${Tag}_tiger_head_side.png" "front=$C\cu_${Tag}_tiger_head_front.png" "pig=$C\cu_${Tag}_pig_head_34.png" "top=$C\cu_${Tag}_pig_top_side.png" "back=$C\cu_${Tag}_pig_back.png"
