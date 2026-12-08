# DIY JUNKIE GRAPHIC STUDIO

Flask-based image-to-SVG converter and print cropper. The studio opens directly without an account, email, password, or Supabase Auth configuration.

## Main features

- Image-to-SVG conversion (PNG, JPG, JPEG, WEBP, BMP; up to 20 MB).
- Vector color count, output width, background, and color-mode controls.
- SVG download and project history.
- Hein Htet logo smoothing and transparent PNG export.
- Print Cropper at `/static/cropper.html`.

## Run on Render

No Supabase Auth environment variables are required. Deploy the repository with the existing Flask/Gunicorn start command.

The app stores generated SVG files and shared project history in:

```text
junkie_graphic_data/
  svg/
  history.json
```

For persistence across redeploys and restarts, attach a Render Persistent Disk and set `DATA_DIR` to its mount path, for example:

```text
/opt/render/project/src/junkie_graphic_data
```

Without a persistent disk, files stored on the service filesystem may be lost when Render replaces the instance.

## Local development

Install packages:

```bash
pip install -r requirements.txt
python svg.py
```

Open `http://127.0.0.1:5000`.

## API routes

| Route | Purpose |
|---|---|
| `GET /` | Open Graphic Studio directly |
| `POST /convert` | Convert an uploaded image to SVG |
| `GET /history` | List saved projects |
| `GET /download/<project_id>` | Download an SVG |
| `GET /png/<project_id>` | PNG export status (not implemented) |

## Access and storage note

Login has been removed. Anyone who can reach the app URL can use the converter, view the shared project history, and download saved SVG files. This is a shared workspace, not a private per-user account system. Do not upload confidential images.

PNG export is not implemented in the server API; the Logo tool can export its canvas as a transparent PNG in the browser.
