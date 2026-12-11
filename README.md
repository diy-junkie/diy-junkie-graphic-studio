# DIY JUNKIE GRAPHIC STUDIO

Browser-only HTML graphic studio. No Python server, Flask, database, login, or cloud project storage is required.

## Features

- Convert PNG, JPG, JPEG, WEBP, and BMP images to SVG in the browser (up to 20 MB).
- Adjust color count, output width, background, and color mode.
- Download generated SVG and PNG files directly to the device.
- Smooth logos and export transparent PNG.
- Print Cropper at `/static/cropper.html`.

## Storage

All image processing happens locally in the browser. The app does not upload images or save projects to a server or database. Download each SVG/PNG file to keep it. Project history is not synchronized between devices.

## Deploy on Render

Create or change the Render service to **Static Site**:

- Repository: `diy-junkie/diy-junkie-graphic-studio`
- Branch: `main`
- Build Command: leave empty
- Publish Directory: `.`

Do not deploy this repository as a Python Web Service. A Static Site serves `index.html` directly.

## Local use

Open `index.html` in a modern browser, or serve the repository folder with any static file server. No package installation or environment variables are needed.
