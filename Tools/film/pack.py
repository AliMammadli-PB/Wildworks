"""The rendered frames of each shot as one small film, to carry them to another machine: blender -b --factory-startup -P Tools/film/pack.py -- <folder with sNN> <out folder> [shot,shot]
Writes sNN.mp4, one picture after another whatever their numbers, and frames.json with the numbers. A shot that is packed already with the same frames is left alone."""
import bpy, json, sys
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; src, out = Path(a[0]).resolve(), Path(a[1]).resolve(); out.mkdir(parents=True, exist_ok=True); book = out / 'frames.json'; had = json.loads(book.read_text()) if book.exists() else {}
only = set(a[2].split(',')) if len(a) > 2 else None
for d in sorted(src.glob('s[0-9]*')):
    if only and d.name[1:].lstrip('0') not in only: continue
    f = sorted(p.name for p in d.glob('[0-9]*.png')); to = out / f'{d.name}.mp4'
    if not f or had.get(d.name) == [int(q[:-4]) for q in f] and to.exists(): continue
    s = bpy.data.scenes.new(d.name); bpy.context.window_manager.windows and setattr(bpy.context.window, 'scene', s); im = bpy.data.images.load(str(d / f[0])); r = s.render; r.resolution_x, r.resolution_y = im.size; r.resolution_percentage = 100; r.fps = 24; s.frame_start, s.frame_end = 1, len(f); s.view_settings.view_transform = 'Standard'; r.use_sequencer = True; r.use_compositing = False
    e = s.sequence_editor_create(); strips = e.strips if hasattr(e, 'strips') else e.sequences; q = strips.new_image(d.name, str(d / f[0]), 1, 1); [q.elements.append(n) for n in f[1:]]; q.frame_final_duration = len(f)
    if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
    r.image_settings.file_format = 'FFMPEG'; m = r.ffmpeg; m.format = 'MPEG4'; m.codec = 'H264'; m.constant_rate_factor = 'PERC_LOSSLESS'; m.ffmpeg_preset = 'GOOD'; m.gopsize = 12; m.audio_codec = 'NONE'; r.filepath = str(to); bpy.ops.render.render(animation=True, scene=s.name); had[d.name] = [int(n[:-4]) for n in f]; book.write_text(json.dumps(had)); print('packed', d.name, len(f), to.stat().st_size // 1024, 'KB', flush=True)
