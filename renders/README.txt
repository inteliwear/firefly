FireFLY — studio film
====================
FireFLY-studio.mp4   18-second, 1920 x 1080, 24 fps film (silent)
FireFLY-studio.blend Editable Blender 4.5 scene, with geometry and fonts packed
FireFLY-top.png      Full-resolution top hero still
FireFLY-bottom.png   Full-resolution underside still

Sequence
  0.0–4.3 s   Top assembly reveal
  4.3–8.3 s   Flip to underside; highlight touch electrode
  8.3–11.6 s  Highlight eight castellated contacts
 11.6–14.7 s  Return to top; highlight RGB LEDs
 14.7–18.0 s  Processor highlight and closing hero view

The model is exported from the ordered 10 x 10 mm castellated PCB.
Via holes are omitted in a temporary presentation copy, as in the web preview.
Castellated contacts, assembly placement, branding and the USB tongue are kept.
The green finish, studio lights and floating yellow rings are presentation
materials/annotations. This is a visualization, not an assembly inspection.
Native board and fabrication files are not modified by the rendering process.

Rebuild from the repository root
  python3 scripts/export_web_model.py --output .build/blender/FireFLY.glb
  /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/render_blender.py -- --render
  ffmpeg -framerate 24 -start_number 1 -i .build/blender/frames/frame_%04d.png -vf "scale=out_color_matrix=bt709,fade=t=in:st=0:d=0.5,fade=t=out:st=17.5:d=0.5" -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart renders/FireFLY-studio.mp4

Use --preview instead of --render for five selected draft frames.
The intermediate frame sequence is intentionally kept outside Git in .build/.
Open the .blend file and press Space in the timeline to preview the motion.

COMPLETE WALKTHROUGH
FireFLY-walkthrough.mp4 adds a narrated, chaptered component-by-component tour.
See WALKTHROUGH.txt for its transcript, captions and editable Blender scene.

CABLE INSERTION
FireFLY-cable.mp4 shows the PCB tongue sliding into a USB-C cable plug.
Two 3200 x 1800 stills and an editable scene are included. See CABLE-RENDER.txt.

CURRENT WEBSITE STILLS — PG.4 (21 OCTOBER 2026)
The hero, top/bottom gallery and interactive model now use
hardware/variants/castellated-power-gpio/FireFLY-power-gpio.kicad_pcb.
The films above remain the archived October 16 revision, labeled on the site.
Rebuild current web assets from the repository root:
  python3 scripts/export_web_model.py
  /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/render_web_pg4.py
Outputs: website/dist/assets/FireFLY.glb, firefly-hero.png, firefly-top.png,
firefly-bottom.png, and board-revision.json (source hash and framing checks).
The export only suppresses vias in a temporary presentation copy. Native
PCB and assembly data are untouched. To export the older ordered PCB, pass
--board hardware/variants/castellated-10x10/FireFLY-castellated.kicad_pcb.
