# Desktop app packaging and shipping

This doc describes how to build and ship the Electron desktop app with the **workflow-server** packaged inside the installer. The **api-server** is **not** part of the desktop app; it runs as a standalone service on a remote server. The desktop app talks to that remote api-server (e.g. via env or build-time API URL).

## Pipeline overview

1. **PyInstaller** – Bundle workflow-server as a standalone executable (no Python required on the user machine).
2. **electron-builder** – Build the Electron app and include the workflow-server executable as an extra resource.
3. **Auto-start server** – When the app is packaged, the main process starts the workflow-server executable and sets `WORKFLOW_DATA_DIR` to the app’s userData folder.
4. **Installer** – electron-builder produces installers (NSIS on Windows, DMG/pkg on macOS, AppImage on Linux).
5. **Auto-update** – electron-updater checks for updates on startup (when packaged) and can download and install them.

## Prerequisites

- **Node.js** and npm (for Electron and Vite).
- **Python 3** with pip (for PyInstaller; only needed at build time).
- **PyInstaller**: install in a venv or globally:
  ```bash
  pip install pyinstaller
  ```
- For **workflow-server** build, install its dependencies first:
  ```bash
  cd workflow-server && pip install -r requirements.txt && cd ..
  ```

## API URL for production (installer)

The **workflow-server** (and frontend) must use your **remote api-server** URL when users run the installer. The api-server is not on the user’s machine, so `localhost:8001` will fail.

Set the API base URL at build time so it is baked into the app and passed to the workflow-server:

- **Option A**: Create a `.env.production` file in the repo root with:
  ```bash
  VITE_API_BASE_URL=https://your-api-server.example.com
  ```
- **Option B**: Set the env var when building:
  ```bash
  set VITE_API_BASE_URL=https://your-api-server.example.com
  npm run build
  ```
  (Use `export` on macOS/Linux.)

The build writes this value to `dist/api-base-url.txt`. When the packaged app starts, Electron reads it and passes `AI_API_BASE_URL` to the workflow-server so prompts, subscription checks, etc. use your remote api-server.

## Build order

Full production build (from repo root):

```bash
npm run build
```

This runs, in order:

1. **build:py** – PyInstaller for workflow-server only  
   - `build:py:workflow` → `workflow-server/dist/workflow-server/` (contains `workflow-server` or `workflow-server.exe`)
2. **build:renderer** – Vite build → `dist/`
3. **electron-builder** – Packs app and copies `workflow-server/dist/workflow-server` into the app’s **extraResources** (so it appears next to the Electron binary at runtime).

### Build only Electron (no PyInstaller)

If you haven’t built the workflow-server yet or want to skip it (e.g. for a quick renderer + Electron test):

```bash
npm run build:electron-only
```

The packaged app will look for the workflow-server executable in resources; if it’s missing, it falls back to spawning `python` with the source files (so Python must be installed and the repo layout present where the app runs).

### Build only workflow-server

```bash
npm run build:py   # or npm run build:py:workflow
```

## Where things live when packaged

- **Electron app** – Built into the usual places (e.g. `dist/` for the renderer, and the app bundle/installer).
- **Workflow server** – In **extraResources**, e.g. `resources/workflow-server/` (or platform equivalent), containing the PyInstaller **onedir** output: executable plus DLLs/deps.

At runtime, when the app is packaged:

- **WORKFLOW_DATA_DIR** is set to `app.getPath('userData')/workflow-server-data` so the workflow server stores DB, preferences, outputs, etc. under the app’s user data directory (persistent and writable).

The **api-server** is not bundled. The desktop app uses your remote api-server URL (e.g. from env or build-time config) for auth, subscription, etc.

## Install location (Windows)

By default the NSIS installer uses **per-user** install (no admin required). The app is **not** installed under `C:\Program Files`.

### Default: per-user install

- **Application files** (exe, resources, workflow-server):  
  `%LocalAppData%\Programs\ComfyRunner`  
  → e.g. `C:\Users\<username>\AppData\Local\Programs\ComfyRunner`
- **User data** (workflow-server DB, logs, preferences):  
  `%APPDATA%\ComfyRunner`  
  → e.g. `C:\Users\<username>\AppData\Roaming\ComfyRunner`

So everything lives under the user’s AppData: app in **Local**, data in **Roaming**. Nothing is written to `C:\Program Files` or `C:\Program Files (x86)`.

### Uninstall

On uninstall, the NSIS uninstaller removes:

- **Install folder** (`%LocalAppData%\Programs\ComfyRunner`) – app files and workflow-server.
- **User data folder** (`%APPDATA%\ComfyRunner`) – DB, logs, preferences (`deleteAppDataOnUninstall: true` in `build.win.nsis`).

**Tip:** Close the app fully (including quitting from the system tray via **Exit**) before uninstalling, so no files are in use and the install folder can be removed cleanly.

### Optional: install to Program Files (per-machine)

To install like a traditional app under `C:\Program Files\ComfyRunner` (one copy for all users, installer will request admin):

In `package.json` under `build.win`, add:

```json
"win": {
  "target": ["nsis"],
  "artifactName": "comfyrunner-setup-${version}.exe",
  "nsis": {
    "perMachine": true
  }
}
```

Then the app installs to `C:\Program Files\ComfyRunner` (or `Program Files (x86)` on 32‑bit). User data still goes to each user’s `%APPDATA%\ComfyRunner`.

## Installer outputs

- **Windows**: NSIS installer, e.g. `dist/comfyrunner-setup-1.0.0.exe`.
- **macOS**: DMG and/or pkg (depending on electron-builder config).
- **Linux**: AppImage (and/or other targets if configured).

Targets are defined under `build.win`, `build.mac`, `build.linux` in `package.json`.

## Code signing (Windows)

Signing your installer and app removes **“Unknown publisher”** and reduces **SmartScreen** warnings so users see your company/app name instead of “Windows protected your PC”.

### 1. Get a code signing certificate

You need a **Windows code signing certificate** from a trusted CA. Two common options:

| Type | Pros | Cons |
|------|------|------|
| **Standard (OV)** | Cheaper, can export for CI (e.g. GitHub Actions). | First installs may show a SmartScreen warning until your app builds reputation. |
| **EV (Extended Validation)** | Immediate trust, no SmartScreen warning. | More expensive, bound to a USB hardware token; harder to use in CI. |

**Where to buy (examples):**

- [DigiCert](https://www.digicert.com/signing/code-signing-certificates)
- [Sectigo (Comodo)](https://sectigo.com/ssl-certificates-tls/code-signing)
- [SSL.com](https://www.ssl.com/certificates/code-signing/)
- [Certum](https://www.certum.eu/certificates/code-signing/)

You receive a **.pfx** (or .p12) file and a password. **Never commit the .pfx or password to git.** Store them in a secure place (e.g. secret manager, CI secrets).

### 1b. Self-signed certificate (internal / testing)

For **internal use or testing** you can use a **self-signed** code signing certificate. The installer will be signed and show a publisher name, but on other PCs Windows will still show **“Unknown publisher”** (or “Publisher: Unknown”) unless those machines install your cert in **Trusted Publishers**. SmartScreen may also block. So self-signed is **not** suitable for public distribution.

**Step 1 – Create the certificate and export to .pfx**

From the repo root, in **PowerShell**:

```powershell
.\scripts\create-self-signed-cert.ps1
```

This creates `comfyrunner-code-sign.pfx` in the current directory with default password `ComfyRunner` and subject `CN=ComfyRunner`. To customize:

```powershell
.\scripts\create-self-signed-cert.ps1 -OutputDir "C:\certs" -Password "YourPassword" -Subject "CN=Your Name or Company"
```

**Step 2 – Build with the certificate**

Set env vars and build (same as for any .pfx):

```powershell
$env:CSC_LINK = "C:\path\to\comfyrunner-code-sign.pfx"
$env:CSC_KEY_PASSWORD = "ComfyRunner"
npm run build
```

Use the path where the script wrote the .pfx (or your custom path) and the password you used.

**Optional – Trust the cert on another PC (so it doesn’t show “Unknown publisher”)**

On each machine where you want the publisher to be trusted:

1. Copy the **.pfx** (or export the cert from it) to that machine.
2. Double‑click the .pfx (or the exported .cer) → **Install Certificate**.
3. Choose **Local Machine** (or Current User) → **Place all certificates in the following store** → **Trusted Publishers** → Finish.

After that, installers signed with this cert will show your publisher name on that PC. Do **not** commit the .pfx to git (it’s in `.gitignore`).

### 2. Configure electron-builder (standard certificate)

**Option A – Environment variables (recommended)**

Set these when building (e.g. in your shell or CI secrets):

- **`CSC_LINK`** – Path to your `.pfx` file (or a base64-encoded string of the file content for CI).
- **`CSC_KEY_PASSWORD`** – Password for the .pfx.

Example (PowerShell, one-off build):

```powershell
$env:CSC_LINK = "C:\path\to\your-certificate.pfx"
$env:CSC_KEY_PASSWORD = "your-certificate-password"
npm run build
```

Example (GitHub Actions): store the .pfx content as a base64 secret (e.g. `CSC_LINK`), set `CSC_LINK` to that value, and set `CSC_KEY_PASSWORD` from a secret.

**Option B – package.json (avoid in shared repos)**

Only if you cannot use env vars (e.g. local script that reads from a safe location):

```json
"win": {
  "certificateFile": "C:\\path\\to\\certificate.pfx",
  "certificatePassword": "your-password"
}
```

Prefer **Option A** so the password and cert path never live in the repo.

### 3. EV certificate

If you use an **EV** certificate (USB token):

- Add **`certificateSubjectName`** in `package.json` under `build.win`. It must match the **“Issued to”** (subject name) of your certificate exactly, e.g. `"Your Company Name"`.

```json
"win": {
  "certificateSubjectName": "Your Company Name"
}
```

- Build and sign on a Windows machine with the token attached (electron-builder will use the token).

### 4. Azure Trusted Signing (cloud, no USB)

Microsoft’s **Azure Trusted Signing** lets you sign without a local .pfx or USB token. Useful for CI.

1. Create a [Trusted Signing account](https://learn.microsoft.com/en-us/azure/trusted-signing/quickstart) in Azure.
2. Create an [App registration](https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-register-app) and a **Secret**; assign the app the role **“Trusted Signing Certificate Profile Signer”**.
3. In `package.json` under `build.win` add `azureSignOptions` (see [electron-builder code signing](https://www.electron.build/code-signing-win.html) and [Microsoft’s JSON config](https://learn.microsoft.com/en-us/azure/trusted-signing/how-to-signing-integrations#create-a-json-file)).
4. Set env vars for the service principal: `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` (see [Azure Identity env vars](https://learn.microsoft.com/en-us/dotnet/api/azure.identity.environmentcredential)).

### 5. Verify signing

After a signed build:

- Right‑click `dist\comfyrunner-setup-1.0.0.exe` → **Properties** → **Digital Signatures**. Your certificate and publisher name should appear.
- Install on a clean VM or machine; the installer should show your publisher name instead of “Unknown publisher.”

## Auto-update

- **electron-updater** is used; when the app is packaged and not in dev, it runs `checkForUpdatesAndNotify()` after app ready.
- **publish** in `package.json` is set for **GitHub** (`provider: "github"`, `owner`, `repo`). You can change `owner`/`repo` to your own.
- For updates to work you must:
  1. Build with a **version** that matches a **GitHub Release** tag (e.g. `1.0.1`).
  2. Upload the installer (and blockmap etc.) as release assets, or use a publish config that does this (e.g. CI that runs `electron-builder --publish always`).
- Users get a silent check on startup; if an update is found, it’s downloaded and can be installed on quit (`autoInstallOnAppQuit: true`).

To publish a new version (example):

1. Bump `version` in `package.json`.
2. Build: `npm run build`.
3. Create a Git tag, e.g. `v1.0.1`.
4. Create a GitHub Release for that tag and attach the artifacts from `dist/` (or use CI to build and publish).

## How to verify

1. **Prerequisites**
   - Python 3 with pip: `python --version`
   - PyInstaller: `pip install pyinstaller` (then `pyinstaller --version`)
   - Workflow-server deps: `cd workflow-server && pip install -r requirements.txt && cd ..`
   - Node deps: `npm install`

2. **Build workflow-server only (quick check)**  
   From repo root:
   ```bash
   npm run build:py
   ```
   - Expect: `workflow-server/dist/workflow-server/` with `workflow-server.exe` (Windows) or `workflow-server` (Mac/Linux).
   - If PyInstaller fails (e.g. missing module), add it to `hiddenimports` in `workflow-server/workflow_server.spec` and rerun.

3. **Full production build**
   ```bash
   npm run build
   ```
   - Expect: `dist/comfyrunner-setup-1.0.0.exe` (Windows) or the equivalent for your OS. No errors from electron-builder about missing `workflow-server/dist/workflow-server`.

4. **Run the packaged app**
   - **Windows**: Run `dist/comfyrunner-setup-1.0.0.exe` to install, then launch the app from the Start Menu/shortcut.
   - **macOS**: Open the `.app` from `dist/` or the DMG.
   - **Linux**: Run the AppImage from `dist/`.
   - The app should start; the workflow-server should auto-start (no Python needed). Check that the app loads and that workflow-server data is written under userData (e.g. `%APPDATA%/comfyrunner/workflow-server-data` on Windows).

5. **Dev fallback (no PyInstaller)**  
   If you run the app **without** building PyInstaller first (e.g. `npm run build:electron-only` then install and run), the packaged app will look for the executable, not find it, and fall back to `python ./workflow-server/main.py`. That only works if Python and the repo are present on the machine, so for a real “downloadable app” you must run the full `npm run build` (with `build:py`).

## Troubleshooting

- **PyInstaller “ModuleNotFoundError”** – Add the missing module to `hiddenimports` in `workflow_server.spec`, then rebuild.
- **Workflow server can’t write DB/preferences** – Ensure the app is setting **WORKFLOW_DATA_DIR** (the packaged main process does this). Check userData path and permissions.
- **Auto-update not finding releases** – Ensure `build.publish` in `package.json` matches your repo and that you have a release with the correct tag and artifacts for the current app version.
- **Build: “from” path missing** – Full build must run `npm run build:py` first so `workflow-server/dist/workflow-server` exists before electron-builder runs.
