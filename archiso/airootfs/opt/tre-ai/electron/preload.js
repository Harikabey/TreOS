import electron from 'electron';

const { contextBridge, ipcRenderer } = electron;

contextBridge.exposeInMainWorld('electronAPI', {
  runCommand: (command) => ipcRenderer.invoke('run-command', { command }),
  installPackage: (packages) => ipcRenderer.invoke('install-package', { packages }),
  fileOperation: (operation) => ipcRenderer.invoke('file-operation', operation),
  organizeDownloads: () => ipcRenderer.invoke('organize-downloads'),
  systemInfo: () => ipcRenderer.invoke('system-info'),
  getOnboardingMemories: () => ipcRenderer.invoke('get-onboarding-memories'),
  clearOnboardingMemories: () => ipcRenderer.invoke('clear-onboarding-memories'),
  checkForUpdates: () => ipcRenderer.invoke('check-for-updates'),
  captureScreen: () => ipcRenderer.invoke('capture-screen'),
  showNotification: (title, body) => ipcRenderer.invoke('show-notification', { title, body }),
});
