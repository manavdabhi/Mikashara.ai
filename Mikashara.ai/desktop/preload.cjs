const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('mikashara', {
  request: (path, options = {}) => ipcRenderer.invoke('api-request', path, options),
  platform: process.platform
});
