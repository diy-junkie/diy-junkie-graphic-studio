# DIY JUNKIE GRAPHIC STUDIO

Flask image-to-SVG converter with Supabase Auth multi-user sign-in.

## What changed

- Email/password sign-up, sign-in, token refresh, and sign-out through Supabase Auth.
- Protected conversion, history, and SVG download endpoints.
- Every authenticated Supabase user gets a separate folder:
  `junkie_graphic_data/users/<supabase-user-id>/`
- A user can only list and download projects stored in their own folder.
- Access tokens are verified against Supabase Auth on protected requests. The browser keeps the session in `sessionStorage`.
- No Supabase service-role key or password is stored in this repository.

## Required Render environment variables

Set these under **Render → your Web Service → Environment**:

| Variable | Value |
|---|---|
| `SUPABASE_URL` | Your Supabase Project URL, e.g. `https://YOUR_PROJECT_REF.supabase.co` |
| `SUPABASE_ANON_KEY` | Your Supabase project's publishable/anon key |

Use the project URL and publishable/anon key from **Supabase → Project Settings → API**. Do not use the service-role key.

After saving the variables, redeploy the Render service.

## Supabase setup

1. Open your Supabase project.
2. Go to **Authentication → Providers → Email** and enable Email.
3. For production, keep email confirmation enabled and configure the SMTP/email settings under **Authentication**.
4. Add your deployed Render URL to **Authentication → URL Configuration → Site URL / Redirect URLs**.
5. Open the app, create an account, confirm the email if requested, then sign in.

This application currently uses Supabase Auth for identity. It does not require a Supabase SQL table because project metadata is stored in per-user JSON files.

## Storage persistence on Render

The current project files and history are stored on the server filesystem, separated by Supabase user ID. Render services without a Persistent Disk can lose local files during redeploys, restarts, or instance replacement.

For persistent project history and SVG files, attach a Render Persistent Disk to the service and mount it at:

```text
/opt/render/project/src/junkie_graphic_data
```

If your Render service uses a different project root, use the equivalent absolute path and set `DATA_DIR` to that path in the service environment. The application currently defaults to the `junkie_graphic_data` folder beside `svg.py`.

## Local development

Install dependencies:

```bash
pip install -r requirements.txt
```

Set environment variables before starting Flask:

```bash
export SUPABASE_URL="https://YOUR_PROJECT_REF.supabase.co"
export SUPABASE_ANON_KEY="YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
python svg.py
```

On Windows PowerShell:

```powershell
$env:SUPABASE_URL="https://YOUR_PROJECT_REF.supabase.co"
$env:SUPABASE_ANON_KEY="YOUR_SUPABASE_PUBLISHABLE_OR_ANON_KEY"
python svg.py
```

Open `http://127.0.0.1:5000`.

## API overview

| Route | Access | Purpose |
|---|---|---|
| `GET /` | Public | App and sign-in UI |
| `POST /auth/signup` | Public | Create Supabase Auth account |
| `POST /auth/login` | Public | Sign in |
| `POST /auth/refresh` | Public | Refresh access token |
| `GET /auth/me` | Authenticated | Return current account |
| `POST /auth/logout` | Authenticated | Sign out |
| `POST /convert` | Authenticated | Convert image and save under current user |
| `GET /history` | Authenticated | Return current user's history only |
| `GET /download/<project_id>` | Authenticated | Download current user's SVG only |

## Important limitations

- Anyone can create an account while Supabase email sign-up is enabled. There is no admin approval or role-based access control yet.
- The app verifies each access token by asking Supabase Auth for the current user. This is secure but adds an Auth API request to protected requests.
- Render local storage is not durable unless a Persistent Disk is attached. For larger-scale multi-user use, move SVG files to private Supabase Storage and metadata to a database with Row Level Security.
- PNG export is not implemented yet.
