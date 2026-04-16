const { app, BrowserWindow, ipcMain } = require('electron');
const path = require('path');
const { PythonShell } = require('python-shell');

let mainWindow;
let pythonProcess;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
    icon: path.join(__dirname, 'python_backend/Sistema.ico'),
    frame: true, // Pode ser false se quiser fazer barra personalizada
    autoHideMenuBar: true
  });

  mainWindow.loadFile(path.join(__dirname, 'src/index.html'));
  
  // Abre o DevTools se necessário para debug
  // mainWindow.webContents.openDevTools();
}

app.whenReady().then(() => {
  createWindow();

  app.on('activate', function () {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', function () {
  if (process.platform !== 'darwin') app.quit();
});

// Comunicação com Python
ipcMain.on('python-command', (event, arg) => {
  let options = {
    mode: 'json',
    pythonOptions: ['-u'], // get print results in real-time
    scriptPath: path.join(__dirname, 'python_backend'),
    args: []
  };

  let pyshell = new PythonShell('bridge.py', options);

  pyshell.send(arg);

  pyshell.on('message', function (message) {
    // Retorna a mensagem para o frontend
    mainWindow.webContents.send('python-reply', message);
  });

  pyshell.on('stderr', function (stderr) {
    console.log('PYTHON ERROR:', stderr);
  });

  pyshell.end(function (err, code, signal) {
    if (err) throw err;
    console.log('The exit code was: ' + code);
    console.log('The exit signal was: ' + signal);
    console.log('finished');
  });
});
