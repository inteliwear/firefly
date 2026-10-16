"""Build the FireFLY 4 x 4 panel; run with KiCad's bundled Python."""
from pathlib import Path
import subprocess,sys
root=Path(__file__).resolve().parents[1]
subprocess.run([sys.executable,'-m','kikit.ui','panelize','--preset','manufacturing/jlcpcb/panel-4x4/panel-preset.json','hardware/FireFLY.kicad_pcb','manufacturing/jlcpcb/panel-4x4/FireFLY-panel-4x4.kicad_pcb'],cwd=root,check=True)
subprocess.run([sys.executable,'scripts/finish_panel.py'],cwd=root,check=True)
