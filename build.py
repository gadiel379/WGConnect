from pathlib import Path
import runpy
base=Path(__file__).resolve().parent
p=base/'wgconnect.py'
s=runpy.run_path(str(p))['src']
(base/'WGConnect-1.0-RC3.py').write_text(''.join('src='+repr(s)+'\n' if line.startswith('src=') else line for line in p.read_text().splitlines(True)))
