# DIY JUNKIE Graphic Studio — Acode Setup

## What this app is
The project contains two connected tools in one Flask web app: **SVG Vector Studio** (account sign-in, image-to-SVG conversion and per-user project history) and **Print Cropper** (print sizing, crop positioning, DPI selection and PNG export). The cropper is also available as a standalone PWA page. This is not a compiled APK.

## Open and edit in Acode
1. Download or clone this repository into a folder on your phone.
2. Open that folder in Acode.
3. Main cropper file: `static/cropper.html`.
4. App install settings: `static/manifest.webmanifest`.
5. Offline cache: `static/sw.js`.
6. App icon: `static/app-icon.svg`.

## Run the combined app locally
Install the Python packages from `requirements.txt`, configure `SUPABASE_URL` and `SUPABASE_ANON_KEY`, then run `python svg.py` in a Python terminal. Open `http://127.0.0.1:5000` for SVG Vector Studio. Use the **PRINT CROPPER** link to open the cropper. The cropper page is also directly available at `http://127.0.0.1:5000/static/cropper.html`.

Acode can edit all project files. A static `file://` preview can open the cropper alone, but it cannot run the Flask authentication/conversion backend or provide the combined app. Use a Python environment/server or the deployed HTTPS app for both tools.

## Install on Android
1. Open the deployed HTTPS app URL in Chrome. The root page opens SVG Vector Studio; choose **PRINT CROPPER** to open the cropper.
2. Wait for the page to load, then open Chrome's menu.
3. Choose **Install app** or **Add to Home screen** if offered.
4. Launch it from the Home Screen.

## Offline behavior
After the app has been opened online once and its app shell has been cached, the cropper page can reopen offline. Images selected by the user are processed locally in the browser and are not uploaded by this cropper.

## Print export note
Large print exports use substantial phone memory. If export fails, lower the DPI or reduce the physical print dimensions. The current cropper limits exports to 120 megapixels and 32,000 pixels per side.
