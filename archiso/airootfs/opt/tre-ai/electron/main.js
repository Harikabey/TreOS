import electron from 'electron';
import { spawn } from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const { app, BrowserWindow, desktopCapturer, dialog, ipcMain, Notification, screen, shell } = electron;
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const AGENT_URL = 'http://127.0.0.1:8767';
const ICON_PATH = '/usr/share/icons/treos-logo.png';
const hasSingleInstanceLock = app.requestSingleInstanceLock();

if (!hasSingleInstanceLock) app.quit();
else {
  app.on('second-instance', () => {
    const [mainWindow] = BrowserWindow.getAllWindows();
    if (!mainWindow) return;
    if (mainWindow.isMinimized()) mainWindow.restore();
    mainWindow.show();
    mainWindow.focus();
  });
}

const readAgentToken = async () => {
  const tokenPath = path.join(app.getPath('home'), '.local/share/tre-ai/agent.token');
  return (await fs.readFile(tokenPath, 'utf8')).trim();
};

const requireTreAIOrigin = (event) => {
  const senderUrl = event.senderFrame?.url;
  if (!senderUrl || new URL(senderUrl).origin !== 'http://localhost:5173') {
    throw new Error('Bu işlem yalnızca Tre AI arayüzünden çağrılabilir.');
  }
};

const agentRequest = async (endpoint, payload, method = 'POST') => {
  const token = await readAgentToken();
  const response = await fetch(`${AGENT_URL}${endpoint}`, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      ...(payload ? { 'Content-Type': 'application/json' } : {}),
    },
    ...(payload ? { body: JSON.stringify(payload) } : {}),
    signal: AbortSignal.timeout(30_000),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `Tre AI ajanı hata verdi (${response.status}).`);
  return result;
};

const runPackageInstaller = (packages) => new Promise((resolve, reject) => {
  const child = spawn(
    '/usr/bin/pkexec',
    ['/usr/bin/pacman', '-S', '--needed', '--noconfirm', ...packages],
    { stdio: ['ignore', 'pipe', 'pipe'] },
  );
  let stdout = '';
  let stderr = '';
  const timeout = setTimeout(() => {
    child.kill('SIGTERM');
    reject(new Error('Paket kurulumu 10 dakika sonra zaman aşımına uğradı.'));
  }, 600_000);
  child.stdout.setEncoding('utf8').on('data', (chunk) => { stdout = `${stdout}${chunk}`.slice(-65536); });
  child.stderr.setEncoding('utf8').on('data', (chunk) => { stderr = `${stderr}${chunk}`.slice(-65536); });
  child.once('error', (error) => {
    clearTimeout(timeout);
    reject(new Error(`pkexec başlatılamadı: ${error.message}`));
  });
  child.once('close', (code) => {
    clearTimeout(timeout);
    if (code !== 0) {
      reject(new Error(`Paket kurulumu başarısız (çıkış kodu ${code}): ${stderr || stdout}`));
      return;
    }
    resolve({ success: true, stdout, stderr });
  });
});

const confirmAction = async (title, message) => {
  const { response } = await dialog.showMessageBox({
    type: 'warning',
    buttons: ['İptal', 'Onayla'],
    defaultId: 0,
    cancelId: 0,
    title,
    message,
    noLink: true,
  });
  return response === 1;
};

const isNewerVersion = (latest, current) => {
  const latestParts = latest.replace(/^v/, '').split('.').map((part) => Number.parseInt(part, 10));
  const currentParts = current.replace(/^v/, '').split('.').map((part) => Number.parseInt(part, 10));
  const length = Math.max(latestParts.length, currentParts.length);
  for (let index = 0; index < length; index += 1) {
    const latestPart = latestParts[index] ?? 0;
    const currentPart = currentParts[index] ?? 0;
    if (latestPart !== currentPart) return latestPart > currentPart;
  }
  return false;
};

const createWindow = () => {
  const mainWindow = new BrowserWindow({
    width: 1280,
    height: 850,
    minWidth: 960,
    minHeight: 640,
    icon: ICON_PATH,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });
  mainWindow.webContents.on('will-navigate', (event, target) => {
    const targetUrl = new URL(target);
    if (targetUrl.protocol !== 'https:' && targetUrl.protocol !== 'http:') {
      event.preventDefault();
    }
  });
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    const targetUrl = new URL(url);
    if (targetUrl.protocol === 'https:' || targetUrl.protocol === 'http:') {
      void shell.openExternal(targetUrl.href);
    }
    return { action: 'deny' };
  });
  void mainWindow.loadURL('http://localhost:5173');
};

const waitForWebApp = async () => {
  let lastError;
  for (let attempt = 0; attempt < 60; attempt += 1) {
    try {
      const response = await fetch('http://localhost:5173', {
        signal: AbortSignal.timeout(1500),
      });
      if (response.ok) return;
      lastError = new Error(`Tre AI web servisi HTTP ${response.status} döndürdü.`);
    } catch (error) {
      lastError = error;
    }
    await new Promise((resolve) => setTimeout(resolve, 2000));
  }
  throw new Error(`Tre AI web servisi 120 saniye içinde başlamadı: ${lastError?.message || 'bilinmeyen hata'}`);
};

ipcMain.handle('capture-screen', async (event) => {
  requireTreAIOrigin(event);
  const sources = await desktopCapturer.getSources({
    types: ['screen'],
    thumbnailSize: screen.getPrimaryDisplay().size,
  });
  if (!sources.length) throw new Error('Yakalanabilir ekran bulunamadı.');
  return `data:image/png;base64,${sources[0].thumbnail.toPNG().toString('base64')}`;
});

ipcMain.handle('show-notification', (event, payload) => {
  requireTreAIOrigin(event);
  if (!Notification.isSupported()) return false;
  new Notification({
    title: typeof payload?.title === 'string' ? payload.title : 'Tre AI',
    body: typeof payload?.body === 'string' ? payload.body : '',
    icon: ICON_PATH,
  }).show();
  return true;
});

ipcMain.handle('run-command', async (event, payload) => {
  requireTreAIOrigin(event);
  if (!payload || typeof payload.command !== 'string') {
    throw new Error('Komut belirtilmedi.');
  }
  return agentRequest('/v1/command', { command: payload.command });
});

ipcMain.handle('install-package', async (event, payload) => {
  requireTreAIOrigin(event);
  const packages = Array.isArray(payload?.packages) ? payload.packages : [];
  if (!packages.length || packages.length > 5 || packages.some((name) => typeof name !== 'string')) {
    throw new Error('Bir ila beş paket adı belirtin.');
  }
  const approved = await confirmAction(
    'Paket kurulumu onayı',
    `Aşağıdaki paketler pacman ile kurulacak:\n\n${packages.join(', ')}\n\nBu işlem sistem dosyalarını değiştirir.`,
  );
  if (!approved) return { success: false, error: 'İşlem kullanıcı tarafından iptal edildi.' };
  const validation = await agentRequest('/v1/package-install', { packages, confirmed: true });
  return runPackageInstaller(validation.packages);
});

ipcMain.handle('file-operation', async (event, payload) => {
  requireTreAIOrigin(event);
  if (!payload || typeof payload.action !== 'string') throw new Error('Dosya işlemi belirtilmedi.');
  const approved = await confirmAction(
    'Dosya işlemi onayı',
    `${payload.action} işlemi aşağıdaki dosyalar üzerinde yapılacak:\n\n${payload.source || payload.directory || ''}`,
  );
  if (!approved) return { success: false, error: 'İşlem kullanıcı tarafından iptal edildi.' };
  return agentRequest('/v1/file-operation', { ...payload, confirmed: true });
});

ipcMain.handle('organize-downloads', async (event) => {
  requireTreAIOrigin(event);
  const approved = await confirmAction(
    'İndirilenler klasörünü düzenle',
    'İndirilenler içindeki dosyalar türlerine göre alt klasörlere taşınacak. Devam edilsin mi?',
  );
  if (!approved) return { success: false, error: 'İşlem kullanıcı tarafından iptal edildi.' };
  return agentRequest('/v1/organize-downloads', { confirmed: true });
});

ipcMain.handle('system-info', (event) => {
  requireTreAIOrigin(event);
  return agentRequest('/v1/system', null, 'GET');
});
ipcMain.handle('get-onboarding-memories', async (event) => {
  requireTreAIOrigin(event);
  const memoriesPath = path.join(app.getPath('home'), '.local/share/tre-ai/user_memories.json');
  try {
    const data = JSON.parse(await fs.readFile(memoriesPath, 'utf8'));
    if (!Array.isArray(data.user_memories)) return [];
    return data.user_memories.filter((memory) => (
      memory
      && ['fact', 'preference', 'interest', 'habit', 'relationship', 'goal'].includes(memory.memory_type)
      && typeof memory.category === 'string'
      && typeof memory.content === 'string'
      && Number.isInteger(memory.importance)
      && memory.importance >= 1
      && memory.importance <= 10
    ));
  } catch (error) {
    if (error?.code === 'ENOENT') return [];
    throw error;
  }
});
ipcMain.handle('clear-onboarding-memories', async (event) => {
  requireTreAIOrigin(event);
  const memoriesPath = path.join(app.getPath('home'), '.local/share/tre-ai/user_memories.json');
  await fs.rm(memoriesPath, { force: true });
});
ipcMain.handle('check-for-updates', async (event) => {
  requireTreAIOrigin(event);
  const response = await fetch('https://tre-ai-app.vercel.app/version.json', {
    headers: { Accept: 'application/json' },
  });
  if (!response.ok) throw new Error(`Güncelleme bilgisi alınamadı (${response.status}).`);
  const data = await response.json();
  if (!data || typeof data.version !== 'string') throw new Error('Güncelleme bilgisi geçersiz.');
  const currentVersion = app.getVersion();
  return {
    updateAvailable: isNewerVersion(data.version, currentVersion),
    currentVersion,
    latestVersion: data.version,
    downloadUrl: typeof data.downloadUrl === 'string'
      ? data.downloadUrl
      : 'https://github.com/Harikabey/tre-ai/releases/latest',
  };
});

if (hasSingleInstanceLock) app.whenReady().then(async () => {
  try {
    await waitForWebApp();
    createWindow();
  } catch (error) {
    dialog.showErrorBox('Tre AI başlatılamadı', error instanceof Error ? error.message : String(error));
    app.quit();
    return;
  }
  app.on('activate', async () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      try {
        await waitForWebApp();
        createWindow();
      } catch (error) {
        dialog.showErrorBox('Tre AI başlatılamadı', error instanceof Error ? error.message : String(error));
      }
    }
  });
});
app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
