"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const electron_1 = require("electron");
// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire object
electron_1.contextBridge.exposeInMainWorld('electronAPI', {
    openFileDialog: () => electron_1.ipcRenderer.invoke('open-file-dialog'),
    saveFileDialog: (defaultPath) => electron_1.ipcRenderer.invoke('save-file-dialog', defaultPath),
    windowClose: () => electron_1.ipcRenderer.invoke('window-close'),
    windowMinimize: () => electron_1.ipcRenderer.invoke('window-minimize'),
    windowMaximize: () => electron_1.ipcRenderer.invoke('window-maximize'),
    windowMove: (deltaX, deltaY) => electron_1.ipcRenderer.invoke('window-move', deltaX, deltaY),
    // Add more API methods as needed
});
