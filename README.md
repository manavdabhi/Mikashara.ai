<div align="center">

<img src="Mikashara.ai/assets/logo.png" width="88" alt="Mikashara.ai scales and book logo">

# Mikashara.ai

[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

**A Windows workspace for asking questions about legal PDFs and checking the pages behind each answer.**

[**Download for Windows x64 · v1.2.2**](https://github.com/manavdabhi/Mikashara.ai/releases/download/v1.2.2/Mikashara.ai-Setup-1.2.2.exe) &nbsp; · &nbsp; [Release notes](https://github.com/manavdabhi/Mikashara.ai/releases/tag/v1.2.2) &nbsp; · &nbsp; [First question](#ask-your-first-question) &nbsp; · &nbsp; [Build from source](#build-from-source)

</div>

<picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/images/workspace-light.png">
  <img src="docs/images/workspace-dark.png" alt="Mikashara.ai workspace with a contract review case selected, a question box, and suggested research prompts">
</picture>

## What's new in 1.2

**Version 1.2.2** lists Manav Dabhi as the Windows publisher. Setup displays Apache 2.0 and contributor credits, and the installed resources include `LICENSE` and `NOTICE`. The research features introduced in 1.2 are unchanged.

The question box is now the home screen. Choose a case, attach a PDF and start with a question in your own words. The current case, statute toggle and selected model are visible as you type.

- **Start with a draft.** Choose *Summarize*, *Find deadlines* or *Review obligations*, then edit the question before sending it.
- **Check an answer.** Expand a citation to read the passage and page number. Open **History** to revisit the answer and its sources.
- **Move between matters.** Switch cases from the question box, use recent cases in the sidebar or press **Ctrl+K** to search cases and tools.
- **Control the motion.** The animated sphere and ribbons react to the pointer. Pause them from the header, switch themes or use the system reduced-motion setting.

<details>
<summary><strong>See the new login screen and both workspace themes</strong></summary>

![Local account sign-in and interactive feature preview](docs/images/login.png)

| Dark workspace | Light workspace |
| :---: | :---: |
| [![Dark workspace](docs/images/workspace-dark.png)](docs/images/workspace-dark.png) | [![Light workspace](docs/images/workspace-light.png)](docs/images/workspace-light.png) |

</details>

## Install on Windows

1. Run [Mikashara.ai-Setup-1.2.2.exe](https://github.com/manavdabhi/Mikashara.ai/releases/download/v1.2.2/Mikashara.ai-Setup-1.2.2.exe). Review the [licensing and usage information](Mikashara.ai/installer/license.txt), choose the installation folder and finish setup. The installer is unsigned.
2. Install and start [Ollama for Windows](https://ollama.com/download/windows). The app bundles its Python backend. Ollama and the models are separate downloads.
3. In PowerShell, download the default chat and embedding models.

```powershell
ollama pull qwen3:8b
ollama pull nomic-embed-text
```

Open **Mikashara.ai** from the desktop or Start menu, create a local account, then check **Settings → Local AI**. If you already have other models, select their installed names and save. The app needs both models for document research. Once downloaded, local models can run offline.

<details>
<summary>Verify the installer download</summary>

Run this command from the folder containing the installer and compare the output with the [release checksum](https://github.com/manavdabhi/Mikashara.ai/releases/download/v1.2.2/SHA256SUMS.txt).

```powershell
Get-FileHash -Algorithm SHA256 ".\Mikashara.ai-Setup-1.2.2.exe"
```

Expected SHA-256 for v1.2.2

```text
1da156b01e13a51521d0e2c866632b1c7ce0387df866b6589b998668074ee27c
```

</details>

## Ask your first question

1. Open **Cases → New case** and name it **Contract review**.
2. Drop a PDF into **Documents**. Wait until the file shows indexed passages.
3. Choose **Ask about this case** and enter a question such as the one below. Turn **Statutes** off to focus on your documents.

> How much notice must each party give before terminating the agreement? Quote the clause and cite the page.

4. Press **Enter** to send. Use **Shift+Enter** for another line. Expand the document citation to compare the answer with the passage.
5. Open **History** and select **Current case only** to see earlier research for this matter.

Use **Statute explorer** to search the included excerpts or paste a provision and find related passages in a case.

## When something needs attention

| What you see | What to check |
| --- | --- |
| Ollama offline | Start Ollama on this computer, then refresh the connection in Settings. |
| Models needed | Run `ollama list` and match both model names in Settings to installed models. |
| A scanned PDF has little or no text | Install Tesseract OCR, make sure `tesseract` is on your Windows PATH, and restart the app. |

## Local data and legal sources

The desktop app stores documents, indexes, account records and history in the Windows user profile, separately from the installation folder. Local files and databases are **unencrypted at rest**. Use non-confidential documents while evaluating the app. Uninstalling can leave case data on the device.

The statute collection contains a limited set of sample excerpts. Check the cited page, current official law and any legal conclusion before relying on an answer.

## Build from source

The [desktop project](Mikashara.ai/) contains the React interface, Electron launcher, FastAPI backend and Windows installer configuration. The original Streamlit prototype is in the repository root. Use the desktop directory for this release.

With Node.js 22.12+ and Python 3.12 installed, run these commands in PowerShell from the repository root.

```powershell
cd Mikashara.ai
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci
$env:Path = "$PWD\.venv\Scripts;$env:Path"
npm run dev
```

See the [desktop build guide](Mikashara.ai/README.md) for packaging instructions.

| Component | Source |
| --- | --- |
| React workspace and local animations | [src](Mikashara.ai/src/) |
| Electron window and desktop API bridge | [desktop](Mikashara.ai/desktop/) |
| PDF extraction, retrieval and question answering | [backend](Mikashara.ai/backend/) |
| Windows setup and agreement | [package.json](Mikashara.ai/package.json) · [installer](Mikashara.ai/installer/) |

## Contributors

| Contributor | Contribution |
| --- | --- |
| [Manav Dabhi](https://github.com/manavdabhi) | UI development, RAG pipeline, API logic and database selection |
| [vivekjignesh07-arch](https://github.com/vivekjignesh07-arch) | Remaining project development |

## License

Except where otherwise noted, original project material is licensed under the **[Apache License 2.0](LICENSE)**. See [NOTICE](NOTICE) for contributor attribution. Third-party libraries, datasets, sample media, externally sourced models and map/transit data retain their respective licenses and terms; Apache 2.0 does not relicense those materials.

The 1.2.2 Windows installer includes Apache 2.0, contributor credits and informational usage notes. Earlier release assets remain available under their original release tags.
