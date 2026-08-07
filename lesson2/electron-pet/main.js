const { app, BrowserWindow, Tray, Menu, ipcMain, nativeImage } = require('electron');
const path = require('path');
const os = require('os');

// Disable hardware acceleration & Chromium disk cache completely for non-admin environment
app.disableHardwareAcceleration();
app.commandLine.appendSwitch('disable-gpu');
app.commandLine.appendSwitch('disable-gpu-shader-disk-cache');
app.commandLine.appendSwitch('disable-gpu-program-cache');
app.commandLine.appendSwitch('disable-http-cache');
app.commandLine.appendSwitch('disk-cache-size', '1');

// Redirect user-data and cache dir to OS temp directory
const tempDir = path.join(os.tmpdir(), 'hippo_pet_cache');
app.setPath('userData', tempDir);
app.setPath('sessionData', tempDir);
app.commandLine.appendSwitch('disk-cache-dir', tempDir);

let petWindow = null;
let chatWindow = null;
let tray = null;

// ── Pet window (transparent, frameless, always-on-top sprite) ──────────────
function createPetWindow() {
  petWindow = new BrowserWindow({
    width: 140,
    height: 140,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });

  petWindow.loadFile(path.join(__dirname, 'src', 'pet.html'));

  // DEBUG: open devtools to check console output — remove once working
  petWindow.webContents.openDevTools({ mode: 'detach' });

  // Position bottom-right on primary display
  const { screen } = require('electron');
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;
  petWindow.setPosition(width - 160, height - 160);

  petWindow.on('closed', () => { petWindow = null; });
}

// ── Chat window (floating panel, hidden on start) ──────────────────────────
function createChatWindow() {
  chatWindow = new BrowserWindow({
    width: 360,
    height: 520,
    frame: false,
    transparent: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    show: false,
    resizable: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });

  chatWindow.loadFile(path.join(__dirname, 'src', 'chat.html'));
  chatWindow.on('closed', () => { chatWindow = null; });
}

// ── System tray ────────────────────────────────────────────────────────────
function createTray() {
  const iconPath = path.join(__dirname, 'assets', 'hippo-tray.png');
  tray = new Tray(nativeImage.createFromPath(iconPath));
  tray.setToolTip('Hippo — Ask your docs');

  const menu = Menu.buildFromTemplate([
    { label: 'Show / Hide Chat', click: toggleChat },
    { type: 'separator' },
    { label: 'Quit', click: () => app.quit() },
  ]);
  tray.setContextMenu(menu);
  tray.on('click', toggleChat);
}

// ── Helpers ────────────────────────────────────────────────────────────────
function showChat() {
  console.log("showChat triggered");
  if (!chatWindow) {
    createChatWindow();
  }
  
  if (petWindow) {
    const { screen } = require('electron');
    const display = screen.getPrimaryDisplay();
    const workArea = display.workArea;
    const [px, py] = petWindow.getPosition();
    
    let chatX = px - 220;
    let chatY = py - 530;

    if (chatX < workArea.x) chatX = workArea.x + 20;
    if (chatY < workArea.y) chatY = Math.max(workArea.y + 20, py - 300);

    chatWindow.setPosition(Math.round(chatX), Math.round(chatY));
  }
  chatWindow.show();
  chatWindow.setAlwaysOnTop(true, 'screen-saver');
  chatWindow.focus();
}

function toggleChat() {
  console.log("toggleChat triggered");
  if (!chatWindow) {
    createChatWindow();
  }
  
  if (chatWindow.isVisible()) {
    chatWindow.hide();
  } else {
    showChat();
  }
}

// ── IPC handlers (called from renderer via preload) ────────────────────────
ipcMain.on('open-chat', () => {
  console.log("IPC open-chat received");
  showChat();
  if (petWindow) petWindow.webContents.send('react');
});

ipcMain.on('close-chat', () => {
  if (chatWindow) chatWindow.hide();
});

ipcMain.on('drag-chat', (_event, { deltaX, deltaY }) => {
  if (!chatWindow) return;
  const [x, y] = chatWindow.getPosition();
  chatWindow.setPosition(x + deltaX, y + deltaY);
});

// ── App lifecycle ──────────────────────────────────────────────────────────
app.whenReady().then(() => {
  createPetWindow();
  createChatWindow();
  createTray();
});

app.on('window-all-closed', (e) => {
  // Keep alive even if all windows closed — tray still runs
  e.preventDefault();
});
