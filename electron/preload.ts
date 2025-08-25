import { contextBridge, ipcRenderer } from 'electron'

// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire object
contextBridge.exposeInMainWorld('electronAPI', {
  openFileDialog: () => ipcRenderer.invoke('open-file-dialog'),
  saveFileDialog: (defaultPath: string) => ipcRenderer.invoke('save-file-dialog', defaultPath),
  windowClose: () => ipcRenderer.invoke('window-close'),
  windowMinimize: () => ipcRenderer.invoke('window-minimize'),
  windowMaximize: () => ipcRenderer.invoke('window-maximize'),
  windowMove: (deltaX: number, deltaY: number) => ipcRenderer.invoke('window-move', deltaX, deltaY),
  // Add more API methods as needed
})

// Type definitions for the exposed API
declare global {
  interface Window {
    electronAPI: {
      openFileDialog: () => Promise<{ canceled: boolean; filePaths: string[] }>
      saveFileDialog: (defaultPath: string) => Promise<{ canceled: boolean; filePath?: string }>
      windowClose: () => Promise<void>
      windowMinimize: () => Promise<void>
      windowMaximize: () => Promise<void>
      windowMove: (deltaX: number, deltaY: number) => Promise<void>
    }
  }
}
