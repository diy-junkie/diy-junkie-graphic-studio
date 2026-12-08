from flask import Flask, request, send_file, render_template_string, jsonify
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from collections import Counter
from pathlib import Path
from io import BytesIO
import json
import uuid
import math
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'junkie_graphic_data'
UPLOAD_DIR = DATA_DIR / 'uploads'
SVG_DIR = DATA_DIR / 'svg'
for folder in (DATA_DIR, UPLOAD_DIR, SVG_DIR):
    folder.mkdir(parents=True, exist_ok=True)
HISTORY_FILE = DATA_DIR / 'history.json'
ALLOWED = {'png', 'jpg', 'jpeg', 'webp', 'bmp'}
MAX_OUTPUT_PIXELS = 80_000_000

HTML = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DIY JUNKIE GRAPHIC STUDIO</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#111827;color:#e5e7eb;font-family:Arial,sans-serif}header{padding:19px 16px;background:#0b1220;border-bottom:1px solid #334155}header h2{margin:0;color:#60a5fa;letter-spacing:1px}header p{margin:7px 0 0;color:#94a3b8;font-size:13px}main{max-width:1120px;margin:auto;padding:16px}.panel{background:#1e293b;border:1px solid #334155;border-radius:12px;padding:16px;margin-bottom:16px}h3{margin:0 0 14px;color:#93c5fd}.tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:15px}.tab{width:auto;margin:0;padding:11px 16px;background:#334155}.tab.active{background:#2563eb}label{display:block;margin:13px 0 6px;font-size:14px}input,select,button{width:100%;padding:11px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:white}input[type=range]{padding:0}button{background:#2563eb;border:0;font-weight:bold;margin-top:12px;cursor:pointer}button:disabled{opacity:.55}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}.preview{background:#fff;border-radius:9px;min-height:210px;display:flex;align-items:center;justify-content:center;overflow:auto;padding:8px;color:#334155}.preview img{max-width:100%;max-height:420px;object-fit:contain}.small{font-size:12px;color:#94a3b8;line-height:1.5}.row{display:flex;gap:10px}.row>*{flex:1}.download{background:#059669}.secondary{background:#475569}.status{padding:10px 0;color:#fbbf24;white-space:pre-wrap;font-size:13px}.hidden{display:none!important}.notice{padding:10px;border-radius:8px;background:#0f172a;color:#cbd5e1;font-size:12px;line-height:1.5;margin-top:12px}.historyItem{padding:9px 0;border-bottom:1px solid #475569;display:flex;justify-content:space-between;gap:10px;align-items:center}.historyItem button{width:auto;margin:0;padding:8px 12px}
</style></head><body>
<header><h2>DIY JUNKIE GRAPHIC STUDIO</h2><p>SVG VECTOR CONVERTER · PHOTO ENHANCER · PRINT EXPORT</p></header>
<main>
<div class="tabs"><button class="tab active" data-tab="vector">SVG VECTOR</button><button class="tab" data-tab="photo">PHOTO ENHANCER</button></div>
<section id="vector" class="panel">
<h3>01 / Image to SVG</h3><input type="file" id="vectorFile" accept="image/png,image/jpeg,image/webp,image/bmp"><p class="small">PNG / JPG / WEBP / BMP · Maximum upload 20 MB</p>
<div class="grid"><div><label>Original Image</label><div class="preview"><img id="vectorOriginal" class="hidden"></div></div><div><label>SVG Preview</label><div class="preview" id="svgPreview">SVG preview will appear here</div></div></div>
<div class="grid"><div><label>Color Count: <span id="colorVal">8</span></label><input type="range" id="colors" min="2" max="24" value="8"><label>Output Width (px)</label><input type="number" id="vectorWidth" min="32" max="1200" value="500"></div><div><label>Background</label><select id="background"><option value="white">White</option><option value="transparent">Transparent</option><option value="black">Black</option></select><label>Color Mode</label><select id="mode"><option value="color">Full Color</option><option value="gray">Grayscale</option><option value="mono">Black & White</option></select></div></div>
<button id="convert">CONVERT TO SVG</button><div id="vectorStatus" class="status"></div><div class="row"><button id="downloadSvg" class="download hidden">DOWNLOAD SVG</button><button id="downloadPng" class="secondary hidden">DOWNLOAD PNG</button></div>
</section>
<section id="photo" class="panel hidden">
<h3>02 / Photo Enhancement & Print Export</h3>
<input type="file" id="photoFile" accept="image/png,image/jpeg,image/webp,image/bmp"><p class="small">Upload a photo to improve sharpness, contrast and colour, then enlarge it for print.</p>
<div class="grid"><div><label>Original</label><div class="preview"><img id="photoOriginal" class="hidden"></div></div><div><label>Enhanced Preview</label><div class="preview"><img id="photoResult" class="hidden"></div></div></div>
<div class="grid"><div><label>Sharpness: <span id="sharpVal">1.5</span></label><input id="sharp" type="range" min="0.5" max="3" step="0.1" value="1.5"><label>Contrast: <span id="contrastVal">1.1</span></label><input id="contrast" type="range" min="0.7" max="1.8" step="0.1" value="1.1"><label>Colour: <span id="colourVal">1.1</span></label><input id="colour" type="range" min="0" max="1.8" step="0.1" value="1.1"></div>
<div><label>Upscale</label><select id="scale"><option value="1">Original size</option><option value="2">2× Upscale</option><option value="4">4× Upscale</option></select><label>Print DPI</label><select id="dpi"><option value="72" selected>72 DPI · Large display / banner</option><option value="100">100 DPI · Vinyl / banner</option><option value="150">150 DPI · Higher detail</option><option value="300">300 DPI · Close viewing</option></select><label>Print width (feet)</label><input id="feet" type="number" min="1" max="10" value="10"></div></div>
<button id="enhance">ENHANCE & PREPARE IMAGE</button><div id="photoStatus" class="status"></div><div class="row"><button id="saveJpg" class="download hidden">DOWNLOAD JPG</button><button id="savePng" class="secondary hidden">DOWNLOAD PNG</button></div>
<div class="notice">Processing runs on this app's server using Pillow. Upscale uses high-quality Lanczos resampling; it enlarges pixels but does not generate missing details like a dedicated AI super-resolution model. Maximum output is limited to 80 megapixels to protect server memory. A 10-foot print's suitable DPI depends on the original image and viewing distance.</div>
</section>
<section class="panel"><h3>03 / Project History</h3><div id="history"><span class="small">Loading...</span></div></section>
</main>
<script>
const $=id=>document.getElementById(id);let vectorFile=null,vectorId=null,photoFile=null,photoBlob=null;
document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active',x===b));$('vector').classList.toggle('hidden',b.dataset.tab!=='vector');$('photo').classList.toggle('hidden',b.dataset.tab!=='photo')});
$('colors').oninput=()=>$('colorVal').textContent=$('colors').value;
[['sharp','sharpVal'],['contrast','contrastVal'],['colour','colourVal']].forEach(([a,b])=>$(a).oninput=()=>$ (b).textContent=$(a).value);
$('vectorFile').onchange=e=>{vectorFile=e.target.files[0]||null;if(!vectorFile)return;$('vectorOriginal').src=URL.createObjectURL(vectorFile);$('vectorOriginal').classList.remove('hidden');$('svgPreview').textContent='Ready to convert';vectorId=null;$('downloadSvg').classList.add('hidden');$('downloadPng').classList.add('hidden')};
$('photoFile').onchange=e=>{photoFile=e.target.files[0]||null;if(!photoFile)return;$('photoOriginal').src=URL.createObjectURL(photoFile);$('photoOriginal').classList.remove('hidden');$('photoResult').classList.add('hidden');photoBlob=null;$('saveJpg').classList.add('hidden');$('savePng').classList.add('hidden');$('photoStatus').textContent='Image loaded: '+photoFile.name};
$('convert').onclick=async()=>{if(!vectorFile){$('vectorStatus').textContent='Select an image first.';return}let fd=new FormData();fd.append('image',vectorFile);fd.append('colors',$('colors').value);fd.append('width',$('vectorWidth').value);fd.append('background',$('background').value);fd.append('mode',$('mode').value);$('convert').disabled=true;$('vectorStatus').textContent='Converting...';try{let r=await fetch('/convert',{method:'POST',body:fd}),d=await r.json();if(!r.ok)throw Error(d.error||'Conversion failed');vectorId=d.id;$('svgPreview').innerHTML=d.svg;$('vectorStatus').textContent='Done · '+d.colors+' colours · '+d.bytes+' bytes';$('downloadSvg').classList.remove('hidden');$('downloadPng').classList.remove('hidden');loadHistory()}catch(e){$('vectorStatus').textContent='Error: '+e.message}$('convert').disabled=false};
$('downloadSvg').onclick=()=>{if(vectorId)location.href='/download/'+vectorId};$('downloadPng').onclick=()=>{if(vectorId)location.href='/png/'+vectorId};
$('enhance').onclick=async()=>{if(!photoFile){$('photoStatus').textContent='Select a photo first.';return}let fd=new FormData();fd.append('image',photoFile);['sharp','contrast','colour','scale','dpi','feet'].forEach(k=>fd.append(k,$(k).value));$('enhance').disabled=true;$('photoStatus').textContent='Enhancing and preparing print output...';try{let r=await fetch('/enhance',{method:'POST',body:fd}),d=await r.json();if(!r.ok)throw Error(d.error||'Enhancement failed');photoBlob=d.id;$('photoResult').src='/preview/'+d.id+'?t='+Date.now();$('photoResult').classList.remove('hidden');$('photoStatus').textContent=`Ready · ${d.width} × ${d.height} px · ${d.dpi} DPI · ${d.print_width_in} in wide · ${d.megapixels} MP`;$('saveJpg').classList.remove('hidden');$('savePng').classList.remove('hidden');loadHistory()}catch(e){$('photoStatus').textContent='Error: '+e.message}$('enhance').disabled=false};
$('saveJpg').onclick=()=>{if(photoBlob)location.href='/photo-download/'+photoBlob+'/jpg'};$('savePng').onclick=()=>{if(photoBlob)location.href='/photo-download/'+photoBlob+'/png'};
async function loadHistory(){try{let r=await fetch('/history'),items=await r.json();$('history').innerHTML='';if(!items.length){$('history').textContent='No projects yet.';return}items.forEach(it=>{let d=document.createElement('div');d.className='historyItem';let s=document.createElement('span');s.textContent=it.name+' · '+it.type+' · '+it.date;d.append(s);if(it.type==='SVG'){let b=document.createElement('button');b.textContent='SVG';b.onclick=()=>location.href='/download/'+it.id;d.append(b)}else{let b=document.createElement('button');b.textContent='JPG';b.onclick=()=>location.href='/photo-download/'+it.id+'/jpg';d.append(b)}$('history').append(d)})}catch(e){$('history').textContent='History unavailable'}}loadHistory();
</script></body></html>'''


def load_history():
    try:
        return json.loads(HISTORY_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []


def save_history(items):
    HISTORY_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding='utf-8')


def add_history(item):
    items = load_history()
    items.insert(0, item)
    save_history(items[:50])


def safe_int(value, default, low, high):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def safe_float(value, default, low, high):
    try:
        return max(low, min(high, float(value)))
    except (TypeError, ValueError):
        return default


def open_uploaded_image(file):
    if not file or not file.filename:
        raise ValueError('No image selected')
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    if ext not in ALLOWED:
        raise ValueError('Unsupported image format. Use PNG, JPG, WEBP or BMP.')
    image = Image.open(file.stream)
    image = ImageOps.exif_transpose(image)
    image.load()
    if image.width * image.height > 50_000_000:
        raise ValueError('Source image is too large. Maximum source size is 50 megapixels.')
    return image


def hex_color(rgb):
    return '#%02x%02x%02x' % tuple(rgb[:3])


def boundary_paths(mask, w, h):
    paths = []
    for y in range(h):
        x = 0
        while x < w:
            if not mask[y * w + x]:
                x += 1
                continue
            start = x
            while x < w and mask[y * w + x]:
                x += 1
            paths.append(f'M{start},{y} H{x} V{y+1} H{start} Z')
    return paths


def make_svg(image, color_count, width, background, mode):
    image = image.convert('RGBA')
    if background != 'transparent':
        bg = (0, 0, 0, 255) if background == 'black' else (255, 255, 255, 255)
        base = Image.new('RGBA', image.size, bg)
        image = Image.alpha_composite(base, image)
    max_width = safe_int(width, 500, 32, 1200)
    new_size = (max_width, max(1, round(image.height * max_width / image.width)))
    image = image.resize(new_size, Image.Resampling.LANCZOS)
    if mode == 'gray':
        image = ImageOps.grayscale(image).convert('RGB')
    elif mode == 'mono':
        image = ImageOps.grayscale(image).point(lambda p: 255 if p > 128 else 0).convert('RGB')
    else:
        image = image.convert('RGB')
    quantized = image.quantize(colors=color_count, method=Image.Quantize.MEDIANCUT).convert('RGB')
    pixels = list(quantized.getdata())
    palette = [c for c, _ in Counter(pixels).most_common(color_count)]
    w, h = quantized.size
    paths_out = []
    for color in palette:
        mask = [1 if p == color else 0 for p in pixels]
        paths = boundary_paths(mask, w, h)
        if paths:
            paths_out.append(f'<path fill="{hex_color(color)}" d="{" ".join(paths)}"/>')
    bg_rect = ''
    if background in ('white', 'black'):
        bg_rect = f'<rect width="{w}" height="{h}" fill="{"#ffffff" if background == "white" else "#000000"}"/>'
    svg = ('<?xml version="1.0" encoding="UTF-8"?>'
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           + bg_rect + ''.join(paths_out) + '</svg>')
    return svg, len(palette), (w, h)


@app.errorhandler(413)
def too_large(_error):
    return jsonify(error='Upload exceeds the 20 MB limit.'), 413


@app.route('/')
def index():
    return render_template_string(HTML)


@app.route('/convert', methods=['POST'])
def convert():
    try:
        image = open_uploaded_image(request.files.get('image'))
        colors = safe_int(request.form.get('colors'), 8, 2, 24)
        svg, used_colors, size = make_svg(
            image, colors, request.form.get('width', 500),
            request.form.get('background', 'white'), request.form.get('mode', 'color'))
        project_id = uuid.uuid4().hex[:12]
        (SVG_DIR / f'{project_id}.svg').write_text(svg, encoding='utf-8')
        add_history({'id': project_id, 'name': secure_filename(request.files['image'].filename),
                     'date': datetime.now().strftime('%Y-%m-%d %H:%M'), 'type': 'SVG',
                     'colors': used_colors, 'size': size})
        return jsonify(id=project_id, svg=svg, colors=used_colors, bytes=len(svg.encode('utf-8')))
    except Exception as exc:
        return jsonify(error=str(exc)), 400


@app.route('/download/<project_id>')
def download_svg(project_id):
    if not project_id.isalnum():
        return 'Invalid project id', 400
    path = SVG_DIR / f'{project_id}.svg'
    if not path.exists():
        return 'SVG not found', 404
    return send_file(path, as_attachment=True, download_name='junkie_vector.svg', mimetype='image/svg+xml')


@app.route('/png/<project_id>')
def download_png(project_id):
    if not project_id.isalnum():
        return 'Invalid project id', 400
    path = SVG_DIR / f'{project_id}.svg'
    if not path.exists():
        return 'SVG not found', 404
    try:
        import cairosvg
        output = BytesIO()
        cairosvg.svg2png(url=str(path), write_to=output)
        output.seek(0)
        return send_file(output, as_attachment=True, download_name='junkie_vector.png', mimetype='image/png')
    except ImportError:
        return jsonify(error='PNG export renderer is not installed. SVG download is available.'), 501


@app.route('/enhance', methods=['POST'])
def enhance():
    try:
        image = open_uploaded_image(request.files.get('image')).convert('RGB')
        sharpness = safe_float(request.form.get('sharp'), 1.5, 0.5, 3.0)
        contrast = safe_float(request.form.get('contrast'), 1.1, 0.7, 1.8)
        colour = safe_float(request.form.get('colour'), 1.1, 0.0, 1.8)
        scale = safe_int(request.form.get('scale'), 1, 1, 4)
        if scale not in (1, 2, 4):
            scale = 1
        dpi = safe_int(request.form.get('dpi'), 100, 72, 300)
        feet = safe_int(request.form.get('feet'), 10, 1, 10)

        # Conservative local enhancement; no paid API or external upload.
        image = ImageEnhance.Contrast(image).enhance(contrast)
        image = ImageEnhance.Color(image).enhance(colour)
        image = ImageEnhance.Sharpness(image).enhance(sharpness)
        if scale > 1:
            target = (image.width * scale, image.height * scale)
            if target[0] * target[1] > MAX_OUTPUT_PIXELS:
                return jsonify(error='Requested upscale exceeds the 80 MP output limit. Choose a smaller scale or image.'), 413
            image = image.resize(target, Image.Resampling.LANCZOS)

        target_width = feet * 12 * dpi
        ratio = target_width / image.width
        target_height = max(1, round(image.height * ratio))
        if target_width * target_height > MAX_OUTPUT_PIXELS:
            max_ratio = math.sqrt(MAX_OUTPUT_PIXELS / (image.width * image.height))
            return jsonify(error=f'This print size would exceed the 80 MP limit at {dpi} DPI. Try a lower DPI (suggested maximum about {max(1, int(dpi * max_ratio / ratio))} DPI) or reduce upscale.'), 413
        # Set the actual output pixel dimensions to the selected print width and DPI.
        image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)

        project_id = uuid.uuid4().hex[:12]
        jpg_path = UPLOAD_DIR / f'{project_id}.jpg'
        png_path = UPLOAD_DIR / f'{project_id}.png'
        # Store full-resolution output with print density metadata.
        image.save(jpg_path, format='JPEG', quality=95, optimize=True, dpi=(dpi, dpi), progressive=True)
        image.save(png_path, format='PNG', optimize=True, dpi=(dpi, dpi))
        preview = image.copy()
        preview.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
        preview.save(UPLOAD_DIR / f'{project_id}_preview.jpg', format='JPEG', quality=85)
        add_history({'id': project_id, 'name': secure_filename(request.files['image'].filename),
                     'date': datetime.now().strftime('%Y-%m-%d %H:%M'), 'type': 'PHOTO',
                     'size': image.size, 'dpi': dpi})
        return jsonify(id=project_id, width=image.width, height=image.height, dpi=dpi,
                       print_width_in=feet * 12, megapixels=round(image.width * image.height / 1_000_000, 1))
    except Exception as exc:
        return jsonify(error=str(exc)), 400


@app.route('/preview/<project_id>')
def photo_preview(project_id):
    if not project_id.isalnum():
        return 'Invalid project id', 400
    path = UPLOAD_DIR / f'{project_id}_preview.jpg'
    if not path.exists():
        return 'Preview not found', 404
    return send_file(path, mimetype='image/jpeg')


@app.route('/photo-download/<project_id>/<fmt>')
def photo_download(project_id, fmt):
    if not project_id.isalnum() or fmt not in ('jpg', 'png'):
        return 'Invalid request', 400
    ext = 'jpg' if fmt == 'jpg' else 'png'
    path = UPLOAD_DIR / f'{project_id}.{ext}'
    if not path.exists():
        return 'Image not found', 404
    mime = 'image/jpeg' if ext == 'jpg' else 'image/png'
    return send_file(path, as_attachment=True, download_name=f'junkie_enhanced.{ext}', mimetype=mime)


@app.route('/history')
def history():
    return jsonify(load_history())


if __name__ == '__main__':
    print('DIY JUNKIE GRAPHIC STUDIO · http://127.0.0.1:5000')
    app.run(host='0.0.0.0', port=5000, debug=False)
