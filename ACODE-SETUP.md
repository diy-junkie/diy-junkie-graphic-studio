# DIY JUNKIE Graphic Studio — Acode Setup

## What this app is
The print cropper is a standalone PWA (Progressive Web App). It runs as a web app on Android and can be installed from a supported browser when served over HTTPS or localhost. It is not a compiled APK.

## Open and edit in Acode
1. Download or clone this repository into a folder on your phone.
2. Open that folder in Acode.
3. Main cropper file: `static/cropper.html`.
4. App install settings: `static/manifest.webmanifest`.
5. Offline cache: `static/sw.js`.
6. App icon: `static/app-icon.svg`.

## Run locally
Use Acode's local preview/server if it serves the project on localhost. Open:
`/static/cropper.html`

If Acode's file preview uses a `file://` URL, the cropper itself can still open, but PWA installation and service-worker offline caching will not work from that URL. Use localhost or the deployed HTTPS URL for installation.

## Install on Android
1. Open the deployed HTTPS cropper URL in Chrome.
2. Wait for the page to load, then open Chrome's menu.
3. Choose **Install app** or **Add to Home screen** if offered.
4. Launch it from the Home Screen.

## Offline behavior
After the app has been opened online once and its app shell has been cached, the cropper page can reopen offline. Images selected by the user are processed locally in the browser and are not uploaded by this cropper.

## Print export note
Large print exports use substantial phone memory. If export fails, lower the DPI or reduce the physical print dimensions. The current cropper limits exports to 120 megapixels and 32,000 pixels per side.
