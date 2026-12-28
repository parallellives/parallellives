// What the game can ask of the program: window.desktop. It is not there in a browser.
const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('desktop', { quit: () => ipcRenderer.send('quit'), full: v => ipcRenderer.invoke('full', v) });
