const { app, BrowserWindow, ipcMain, shell, Menu } = require('electron');
const { spawn } = require('child_process');
const crypto = require('crypto');
const net = require('net');
const path = require('path');
const fs = require('fs');

let backend;
let port;
const token = crypto.randomBytes(32).toString('hex');
const projectRoot = path.join(__dirname, '..');

function availablePort() {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const found = server.address().port;
      server.close(() => resolve(found));
    });
  });
}

function launchBackend() {
  const env = {
    ...process.env,
    MIKASHARA_PORT: String(port),
    MIKASHARA_DESKTOP_TOKEN: token,
    MIKASHARA_DATA_DIR: path.join(app.getPath('userData'), 'data')
  };
  const command = app.isPackaged
    ? path.join(process.resourcesPath, 'backend', 'backend_server.exe')
    : 'python';
  const args = app.isPackaged ? [] : ['-m', 'backend.desktop_server'];
  backend = spawn(command, args, { cwd: app.isPackaged ? path.dirname(command) : projectRoot, env, windowsHide: true, stdio: 'ignore' });
  backend.on('error', (error) => console.error('Backend launch failed:', error));
}

async function waitForBackend() {
  for (let i = 0; i < 90; i++) {
    if (backend?.exitCode !== null) break;
    try {
      const response = await fetch(`http://127.0.0.1:${port}/ready`, { headers: { 'x-desktop-token': token }, signal: AbortSignal.timeout(2000) });
      if (response.ok) return;
    } catch (_) {}
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  throw new Error('The local backend could not start. Check the application installation and local data directory.');
}

function createWindow() {
  const win = new BrowserWindow({
    width: 1440, height: 900, minWidth: 1050, minHeight: 680,
    title: 'Mikashara.ai',
    icon: path.join(projectRoot, 'assets', 'icon.ico'),
    backgroundColor: '#f4f5f7',
    show: false,
    webPreferences: { preload: path.join(__dirname, 'preload.cjs'), contextIsolation: true, nodeIntegration: false, sandbox: true }
  });
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('https://')) shell.openExternal(url);
    return { action: 'deny' };
  });
  win.webContents.on('will-navigate', event => event.preventDefault());
  if (app.isPackaged) win.loadFile(path.join(projectRoot, 'dist', 'index.html'));
  else win.loadURL('http://127.0.0.1:5173');
  win.once('ready-to-show', () => win.show());
}

ipcMain.handle('api-request', async (_event, apiPath, options) => {
  if (typeof apiPath !== 'string' || !apiPath.startsWith('/') || apiPath.startsWith('//')) throw new Error('Invalid API path');
  const method = options?.method || 'GET';
  if (!['GET', 'POST', 'DELETE'].includes(method)) throw new Error('Invalid method');
  const headers = { 'x-desktop-token': token };
  let body;
  if (options?.file) {
    const form = new FormData();
    form.append('file', new Blob([Buffer.from(options.file.bytes)], { type: 'application/pdf' }), options.file.name);
    body = form;
  } else if (options?.body !== undefined) {
    headers['content-type'] = 'application/json';
    body = JSON.stringify(options.body);
  }
  try {
    const response = await fetch(`http://127.0.0.1:${port}${apiPath}`, { method, headers, body, signal: AbortSignal.timeout(180000) });
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (${response.status})`);
    return data;
  } catch (error) { throw new Error(error.message || 'Backend unavailable'); }
});

app.whenReady().then(async () => {
  app.setAppUserModelId('ai.mikashara.desktop');
  Menu.setApplicationMenu(null);
  port = await availablePort();
  launchBackend();
  try { await waitForBackend(); } catch (error) { console.error(error); }
  createWindow();
});
app.on('window-all-closed', () => app.quit());
app.on('before-quit', () => { if (backend && backend.exitCode === null) backend.kill(); });
