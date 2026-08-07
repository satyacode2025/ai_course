// NOTE: window.petBridge is the IPC bridge exposed by preload.js
// We cannot use window.hippo — that name is taken by the DOM SVG element id="hippo"

let isClicking = false;

function handlePetClick(e) {
  if (e) {
    e.preventDefault();
    e.stopPropagation();
  }
  if (isClicking) return;
  isClicking = true;
  setTimeout(() => { isClicking = false; }, 300);

  console.log('[pet] click! petBridge available:', !!window.petBridge);
  if (window.petBridge && window.petBridge.openChat) {
    window.petBridge.openChat();
  } else {
    console.error('[pet] window.petBridge not available');
  }
  playReact();
}

document.addEventListener('DOMContentLoaded', () => {
  const wrap = document.getElementById('pet-wrap');
  if (wrap) {
    wrap.addEventListener('click', handlePetClick);
  }

  // Triggered from main process when an answer arrives
  if (window.petBridge && window.petBridge.onReact) {
    window.petBridge.onReact(() => playReact());
  }

  console.log('[pet] single click listener attached to #pet-wrap.');
});

function playReact() {
  const svgEl = document.getElementById('hippo');
  if (!svgEl) return;
  svgEl.classList.remove('reacting');
  void svgEl.offsetWidth;
  svgEl.classList.add('reacting');
  svgEl.addEventListener('animationend', () => {
    svgEl.classList.remove('reacting');
  }, { once: true });
}
