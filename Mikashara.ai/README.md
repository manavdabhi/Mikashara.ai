# Mikashara.ai desktop development

For installer downloads, screenshots, model setup and a walk-through, see the [project README](../README.md).

## Run on Windows

Use Python 3.12, Node.js 22.12+ and PowerShell. Run these commands in this directory.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci
$env:Path = "$PWD\.venv\Scripts;$env:Path"
npm run dev
```

Electron launches the Python service on a loopback port, waits for readiness and opens the React interface. The preload bridge passes requests to the main process, which attaches a per-launch desktop token. The default Ollama endpoint is `http://localhost:11434`.

## Package a Windows x64 release

Run `npm run dist:win` in this directory. Vite builds the interface, PyInstaller bundles the local backend, and electron-builder creates the assisted NSIS setup. The Windows packaging hook embeds the application icon before compression.

For v1.2.0 the output is `release/1.2.0/Mikashara.ai-Setup-1.2.0.exe`. Future installer builds include [Apache 2.0 and informational usage notes](installer/license.txt), the repository LICENSE and NOTICE files, the installation folder chooser and shortcuts. It is unsigned.

## Data storage

Electron passes its user-data directory's `data` subfolder to the backend. This holds account and case databases, uploaded PDFs and document indexes. The files are unencrypted at rest and can remain after uninstalling. Use non-confidential material for testing.

## License and contributors

The desktop application uses the repository's [Apache License 2.0](../LICENSE). See [NOTICE](../NOTICE) and the [project contributor credits](../README.md#contributors).
