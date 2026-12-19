from pathlib import Path
for n in "make studio rig fx finish".split():
 p=Path(__file__).parent/(n+'.py')
 if p.exists():exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"))
