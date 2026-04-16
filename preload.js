const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('electronAPI', {
  sendToPython: (data) => ipcRenderer.send('python-command', data),
  onPythonReply: (callback) => ipcRenderer.on('python-reply', (event, ...args) => callback(...args)),
  onLog: (callback) => ipcRenderer.on('python-log', (event, ...args) => callback(...args))
});
