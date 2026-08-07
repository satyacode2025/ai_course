const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('petBridge', {
  openChat:  ()           => ipcRenderer.send('open-chat'),
  closeChat: ()           => ipcRenderer.send('close-chat'),
  dragChat:  (dx, dy)     => ipcRenderer.send('drag-chat', { deltaX: dx, deltaY: dy }),
  onReact:   (callback)   => ipcRenderer.on('react', callback),
});
