"""Build the FireFLY panel (3 x 3 default); run with KiCad's bundled Python."""
from pathlib import Path
import argparse, subprocess, sys
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--size',type=int,choices=[2,3,4],default=3)
args=parser.parse_args()
name=f'{args.size}x{args.size}'
folder=f'manufacturing/jlcpcb/panel-{name}'
subprocess.run([sys.executable,'-m','kikit.ui','panelize','--preset',f'{folder}/panel-preset.json','hardware/FireFLY.kicad_pcb',f'{folder}/FireFLY-panel-{name}.kicad_pcb'],cwd=root,check=True)
subprocess.run([sys.executable,'scripts/finish_panel.py','--size',str(args.size)],cwd=root,check=True)
