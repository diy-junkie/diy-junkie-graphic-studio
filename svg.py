import colorsys
import json
import math
import os
import re
import uuid
from collections import Counter
from datetime import datetime
from functools import wraps
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import Flask, g, jsonify, render_template_string, request, send_file
from PIL import Image, ImageOps

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("DATA_DIR", str(BASE_DIR / "junkie_graphic_data"))).expanduser().resolve()
USERS_DIR = DATA_DIR / "users"
USERS_DIR.mkdir(parents=True, exist_ok=True)

SUPABASE_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")
ALLOWED = {"png", "jpg", "jpeg", "webp", "bmp"}


def supabase_request(path, method="GET", payload=None, access_token=None):
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise RuntimeError("Authentication is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY.")
    headers = {
        "apikey": SUPABASE_ANON_KEY,
        "Content-Type": "application/json",
    }
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = Request(f"{SUPABASE_URL}/auth/v1/{path}", data=body, headers=headers, method=method)
    try:
        with urlopen(req, timeout=15) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8"))
            message = detail.get("msg") or detail.get("message") or detail.get("error_description") or detail.get("error") or "Authentication request failed."
        except Exception:
            message = "Authentication request failed."
        raise ValueError(message) from exc
    except (URLError, TimeoutError) as exc:
        raise RuntimeError("Cannot connect to the authentication service.") from exc


def current_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header[7:].strip()
    if not token:
        return None
    try:
        user = supabase_request("user", access_token=token)
        if not user.get("id"):
            return None
        return user
    except Exception:
        return None


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        user = current_user()
        if not user:
            return jsonify(error="Authentication required. Please sign in again."), 401
        g.current_user = user
        return fn(*args, **kwargs)
    return wrapped


def user_storage(user):
    # Supabase supplies the authenticated UUID. Never accept a user ID from the client.
    user_id = str(user["id"])
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", user_id):
        raise ValueError("Invalid authenticated user ID.")
    root = USERS_DIR / user_id
    svg_dir = root / "svg"
    svg_dir.mkdir(parents=True, exist_ok=True)
    return root, svg_dir, root / "history.json"


def load_history(history_file):
    try:
        data = json.loads(history_file.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, ValueError, TypeError):
        return []


def save_history(history_file, items):
    history_file.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def hex_color(rgb):
    return "#%02x%02x%02x" % tuple(rgb[:3])


def boundary_paths(mask, width, height):
    paths = []
    for y in range(height):
        x = 0
        while x < width:
            if not mask[y * width + x]:
                x += 1
                continue
            start = x
            while x < width and mask[y * width + x]:
                x += 1
            paths.append(f"M{start},{y} H{x} V{y+1} H{start} Z")
    return paths


def make_svg(image, color_count, width, background, mode):
    image = ImageOps.exif_transpose(image).convert("RGBA")
    if background != "transparent":
        base_color = (0, 0, 0, 255) if background == "black" else (255, 255, 255, 255)
        base = Image.new("RGBA", image.size, base_color)
        image = Image.alpha_composite(base, image)

    max_width = max(32, min(1200, int(width)))
    ratio = max_width / image.width
    image = image.resize((max_width, max(1, round(image.height * ratio))), Image.Resampling.LANCZOS)

    if mode == "gray":
        image = ImageOps.grayscale(image).convert("RGB")
    elif mode == "mono":
        image = ImageOps.grayscale(image).point(lambda p: 255 if p > 128 else 0).convert("RGB")
    else:
        image = image.convert("RGB")

    count = max(2, min(24, int(color_count)))
    quantized = image.quantize(colors=count, method=Image.Quantize.MEDIANCUT).convert("RGB")
    pixels = list(quantized.getdata())
    palette = Counter(pixels)
    selected = [color for color, _ in palette.most_common(count)]
    width, height = quantized.size
    output = []

    for color in selected:
        mask = [1 if pixel == color else 0 for pixel in pixels]
        paths = boundary_paths(mask, width, height)
        if paths:
            output.append(f'<path fill="{hex_color(color)}" d="{" ".join(paths)}"/>')

    bg_rect = ""
    if background == "white":
        bg_rect = f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
    elif background == "black":
        bg_rect = f'<rect width="{width}" height="{height}" fill="#000000"/>'

    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'{bg_rect}{"".join(output)}</svg>'
    )
    return svg, len(selected), (width, height)


HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DIY JUNKIE GRAPHIC STUDIO</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#111827;color:#e5e7eb;font-family:Arial,sans-serif}
header{padding:20px;background:#0b1220;border-bottom:1px solid #334155}
header h2{margin:0;color:#60a5fa;letter-spacing:1px}
header p{color:#94a3b8;font-size:13px}
main{max-width:1100px;margin:auto;padding:16px}
.panel{background:#1e293b;border:1px solid #334155;border-radius:12px;padding:16px;margin-bottom:16px}
h3{margin-top:0;color:#93c5fd}
.toolNav{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.toolNav a{display:inline-block;padding:9px 12px;border:1px solid #3b82f6;border-radius:8px;color:#bfdbfe;text-decoration:none;font-size:12px;font-weight:bold}.toolNav a:hover{background:#1d4ed8;color:#fff}
label{display:block;margin:13px 0 6px;font-size:14px}
input,select,button{width:100%;padding:12px;border-radius:8px;border:1px solid #475569;background:#0f172a;color:white}
input[type=range]{padding:0}
button{background:#2563eb;border:0;font-weight:bold;margin-top:12px;cursor:pointer}
button:disabled{opacity:.5}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}
.preview{background:#fff;border-radius:10px;min-height:250px;display:flex;align-items:center;justify-content:center;overflow:auto;padding:10px}
.preview img{max-width:100%;max-height:500px;object-fit:contain}
#svgPreview{width:100%;max-height:550px}
.small{font-size:12px;color:#94a3b8}
.row{display:flex;justify-content:space-between;gap:10px;align-items:center}
.row span{color:#60a5fa}
.download{background:#059669}
.secondary{background:#475569}
#status{padding:10px;color:#fbbf24;white-space:pre-wrap}
.historyItem{padding:10px;border-bottom:1px solid #475569;display:flex;justify-content:space-between;gap:10px;align-items:center}
.historyItem button{width:auto;margin:0;padding:8px}
.authGrid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}
.hidden{display:none!important}
#authStatus{color:#fbbf24;white-space:pre-wrap}
</style>
</head>
<body>
<header>
 <div class="row">
  <div><h2>DIY JUNKIE GRAPHIC STUDIO</h2><p>IMAGE TO SVG VECTOR CONVERTER · MULTI-USER CLOUD</p></div>
  <nav class="toolNav"><a href="/static/cropper.html">PRINT CROPPER</a></nav>
  <div id="account" class="small">Signed out</div>
 </div>
</header>
<main>
<section class="panel" id="authPanel">
 <h3>Account Access</h3>
 <div id="authForms" class="authGrid">
  <div>
   <label>Email</label><input id="email" type="email" autocomplete="email" placeholder="you@example.com">
   <label>Password</label><input id="password" type="password" autocomplete="current-password" placeholder="At least 8 characters">
   <button id="loginBtn">SIGN IN</button>
   <button id="signupBtn" class="secondary">CREATE ACCOUNT</button>
  </div>
  <div><p class="small">Each account has its own project history and SVG files. Sign in to use the studio.</p></div>
 </div>
 <div id="signedIn" class="hidden row"><span id="signedEmail"></span><button id="logoutBtn" class="secondary" style="width:auto">SIGN OUT</button></div>
 <p id="authStatus"></p>
</section>

<div id="studio" class="hidden">
 <div class="panel">
  <h3>01 / Import Image</h3>
  <input type="file" id="file" accept="image/png,image/jpeg,image/webp,image/bmp">
  <p class="small">Supported: PNG / JPG / JPEG / WEBP / BMP · Max 20 MB</p>
  <div class="grid">
   <div><label>Original Image</label><div class="preview"><img id="original" style="display:none"></div></div>
   <div><label>Vector Preview</label><div class="preview" id="svgPreview">SVG Preview</div></div>
  </div>
 </div>
 <div class="panel">
  <h3>02 / Vector Settings</h3>
  <div class="grid">
   <div>
    <label>Color Count: <span id="colorVal">8</span></label><input type="range" id="colors" min="2" max="24" value="8">
    <label>Image Width (px)</label><input type="number" id="width" min="32" max="1200" value="500">
   </div>
   <div>
    <label>Background</label><select id="background"><option value="white">White</option><option value="transparent">Transparent</option><option value="black">Black</option></select>
    <label>Color Mode</label><select id="mode"><option value="color">Full Color</option><option value="gray">Grayscale</option><option value="mono">Black & White</option></select>
   </div>
  </div>
  <button id="convert">CONVERT TO SVG</button>
  <div id="status"></div>
  <button id="download" class="download hidden">DOWNLOAD SVG</button>
  <button id="png" class="secondary hidden">PNG EXPORT INFO</button>
 </div>
 <div class="panel">
  <h3>03 / My Project History</h3><div id="history"><span class="small">Loading...</span></div>
 </div>
</div>
</main>
<script>
let currentFile=null, currentId=null, accessToken=null, refreshToken=null;
const $=id=>document.getElementById(id);
const setAuthStatus=message=>$("authStatus").textContent=message;

function showSignedIn(user){
 $("authForms").classList.add("hidden"); $("signedIn").classList.remove("hidden");
 $("studio").classList.remove("hidden"); $("account").textContent=user.email||"Signed in";
 $("signedEmail").textContent=user.email||"Account connected";
 $("authPanel").classList.remove("hidden");
 loadHistory();
}
function showSignedOut(){
 accessToken=null; refreshToken=null;
 sessionStorage.removeItem("jj_access"); sessionStorage.removeItem("jj_refresh");
 $("authForms").classList.remove("hidden"); $("signedIn").classList.add("hidden");
 $("studio").classList.add("hidden"); $("account").textContent="Signed out";
 $("history").textContent="Sign in to view your projects.";
}
function saveSession(data){
 accessToken=data.access_token; refreshToken=data.refresh_token;
 if(accessToken)sessionStorage.setItem("jj_access",accessToken);
 if(refreshToken)sessionStorage.setItem("jj_refresh",refreshToken);
}
async function authPost(path,payload){
 const response=await fetch("/auth/"+path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});
 const data=await response.json();
 if(!response.ok)throw new Error(data.error||"Authentication failed");
 return data;
}
async function refreshSession(){
 if(!refreshToken)return false;
 try{
  const data=await authPost("refresh",{refresh_token:refreshToken});
  saveSession(data); return true;
 }catch(e){showSignedOut();return false;}
}
async function apiFetch(url,options={},retry=true){
 options.headers=options.headers||{};
 if(accessToken)options.headers.Authorization="Bearer "+accessToken;
 let response=await fetch(url,options);
 if(response.status===401 && retry && await refreshSession()){
  options.headers.Authorization="Bearer "+accessToken;
  response=await fetch(url,options);
 }
 return response;
}
async function verifySession(){
 accessToken=sessionStorage.getItem("jj_access");
 refreshToken=sessionStorage.getItem("jj_refresh");
 if(!accessToken){showSignedOut();return;}
 try{
  const response=await apiFetch("/auth/me");
  if(!response.ok)throw new Error("Session expired");
  showSignedIn(await response.json());
 }catch(e){showSignedOut();}
}
$("loginBtn").onclick=async()=>{
 try{
  const data=await authPost("login",{email:$("email").value.trim(),password:$("password").value});
  if(!data.access_token)throw new Error("Sign-in did not return a session. Check email confirmation settings.");
  saveSession(data); setAuthStatus(""); showSignedIn(data.user||{email:$("email").value.trim()});
 }catch(e){setAuthStatus(e.message);}
};
$("signupBtn").onclick=async()=>{
 try{
  const email=$("email").value.trim(), password=$("password").value;
  if(password.length<8)throw new Error("Use a password with at least 8 characters.");
  const data=await authPost("signup",{email,password});
  if(data.access_token){saveSession(data);showSignedIn(data.user||{email});setAuthStatus("Account created.");}
  else setAuthStatus("Account created. Check your email to confirm, then sign in.");
 }catch(e){setAuthStatus(e.message);}
};
$("logoutBtn").onclick=async()=>{
 try{await apiFetch("/auth/logout",{method:"POST"});}catch(e){}
 showSignedOut();setAuthStatus("Signed out.");
};
$("colors").oninput=()=> $("colorVal").textContent=$("colors").value;
$("file").onchange=e=>{
 const file=e.target.files[0]; if(!file)return;
 currentFile=file; currentId=null;
 $("original").src=URL.createObjectURL(file); $("original").style.display="block";
 $("svgPreview").textContent="Ready to convert";
 $("download").classList.add("hidden"); $("png").classList.add("hidden");
 $("status").textContent="Image loaded: "+file.name;
};
$("convert").onclick=async()=>{
 if(!currentFile){$("status").textContent="Please select an image.";return;}
 $("convert").disabled=true; $("status").textContent="Converting... Please wait.";
 const fd=new FormData();
 fd.append("image",currentFile); fd.append("colors",$("colors").value);
 fd.append("width",$("width").value); fd.append("background",$("background").value);
 fd.append("mode",$("mode").value);
 try{
  const response=await apiFetch("/convert",{method:"POST",body:fd});
  const data=await response.json(); if(!response.ok)throw new Error(data.error||"Conversion failed");
  currentId=data.id; $("svgPreview").innerHTML=data.svg;
  $("status").textContent="Conversion successful! Colors: "+data.colors+" | SVG size: "+data.bytes+" bytes";
  $("download").classList.remove("hidden"); $("png").classList.remove("hidden"); loadHistory();
 }catch(e){$("status").textContent="Error: "+e.message;}
 $("convert").disabled=false;
};
$("download").onclick=()=>{if(currentId)downloadProject(currentId);};
$("png").onclick=()=>{$("status").textContent="PNG export is not implemented yet. Download the SVG and export it from a vector editor.";};
async function downloadProject(id){
 const response=await apiFetch("/download/"+encodeURIComponent(id));
 if(!response.ok){$("status").textContent="Download failed. Please sign in again.";return;}
 const blob=await response.blob(), url=URL.createObjectURL(blob), link=document.createElement("a");
 link.href=url;link.download="junkie_vector.svg";document.body.appendChild(link);link.click();link.remove();URL.revokeObjectURL(url);
}
async function loadHistory(){
 try{
  const response=await apiFetch("/history"); if(!response.ok)throw new Error("History unavailable");
  const items=await response.json(); $("history").innerHTML="";
  if(!items.length){$("history").textContent="No projects yet.";return;}
  items.forEach(item=>{
   const div=document.createElement("div");div.className="historyItem";
   const name=document.createElement("span");name.textContent=item.name+" · "+item.date;
   const btn=document.createElement("button");btn.textContent="SVG";btn.onclick=()=>downloadProject(item.id);
   div.append(name,btn);$("history").append(div);
  });
 }catch(e){$("history").textContent=e.message;}
}
verifySession();
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/auth/signup", methods=["POST"])
def auth_signup():
    try:
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip()
        password = str(data.get("password", ""))
        if not email or len(password) < 8:
            return jsonify(error="Enter a valid email and a password with at least 8 characters."), 400
        result = supabase_request("signup", method="POST", payload={"email": email, "password": password})
        return jsonify(result)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    except Exception as exc:
        return jsonify(error=str(exc)), 503


@app.route("/auth/login", methods=["POST"])
def auth_login():
    try:
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip()
        password = str(data.get("password", ""))
        if not email or not password:
            return jsonify(error="Email and password are required."), 400
        result = supabase_request("token?grant_type=password", method="POST", payload={"email": email, "password": password})
        return jsonify(result)
    except ValueError as exc:
        return jsonify(error=str(exc)), 401
    except Exception as exc:
        return jsonify(error=str(exc)), 503


@app.route("/auth/refresh", methods=["POST"])
def auth_refresh():
    try:
        data = request.get_json(silent=True) or {}
        refresh_token = str(data.get("refresh_token", "")).strip()
        if not refresh_token:
            return jsonify(error="Refresh token is required."), 400
        result = supabase_request("token?grant_type=refresh_token", method="POST", payload={"refresh_token": refresh_token})
        return jsonify(result)
    except ValueError as exc:
        return jsonify(error=str(exc)), 401
    except Exception as exc:
        return jsonify(error=str(exc)), 503


@app.route("/auth/me")
@login_required
def auth_me():
    user = g.current_user
    return jsonify(id=user.get("id"), email=user.get("email"))


@app.route("/auth/logout", methods=["POST"])
@login_required
def auth_logout():
    try:
        token = request.headers.get("Authorization", "")[7:]
        supabase_request("logout", method="POST", access_token=token)
    except Exception:
        pass
    return jsonify(ok=True)


@app.route("/convert", methods=["POST"])
@login_required
def convert():
    try:
        file = request.files.get("image")
        if not file or not file.filename:
            return jsonify(error="No image selected."), 400
        ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
        if ext not in ALLOWED:
            return jsonify(error="Unsupported image format."), 400

        image = Image.open(file.stream)
        image.load()
        svg, used_colors, size = make_svg(
            image,
            int(request.form.get("colors", 8)),
            int(request.form.get("width", 500)),
            request.form.get("background", "white"),
            request.form.get("mode", "color"),
        )

        _, svg_dir, history_file = user_storage(request.current_user)
        project_id = uuid.uuid4().hex
        svg_path = svg_dir / f"{project_id}.svg"
        svg_path.write_text(svg, encoding="utf-8")

        history = load_history(history_file)
        history.insert(0, {
            "id": project_id,
            "name": Path(file.filename).name,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "colors": used_colors,
            "size": size,
        })
        save_history(history_file, history[:100])

        return jsonify(id=project_id, svg=svg, colors=used_colors, bytes=len(svg.encode("utf-8")))
    except (ValueError, OSError) as exc:
        return jsonify(error=str(exc)), 400
    except Exception:
        app.logger.exception("SVG conversion failed")
        return jsonify(error="Conversion failed. Check the image and settings."), 500


@app.route("/download/<project_id>")
@login_required
def download_svg(project_id):
    if not re.fullmatch(r"[0-9a-f]{32}", project_id):
        return jsonify(error="SVG not found."), 404
    _, svg_dir, _ = user_storage(request.current_user)
    path = svg_dir / f"{project_id}.svg"
    if not path.is_file():
        return jsonify(error="SVG not found."), 404
    return send_file(path, as_attachment=True, download_name="junkie_vector.svg", mimetype="image/svg+xml")


@app.route("/png/<project_id>")
@login_required
def download_png(project_id):
    return jsonify(error="PNG export is not implemented yet. Download the SVG and export it from a vector editor."), 501


@app.route("/history")
@login_required
def history():
    _, _, history_file = user_storage(request.current_user)
    return jsonify(load_history(history_file))


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify(error="Image exceeds the 20 MB upload limit."), 413


if __name__ == "__main__":
    print("DIY JUNKIE GRAPHIC STUDIO")
    print("Open browser: http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=False)
