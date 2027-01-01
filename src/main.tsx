import './app.css';
import { APP_HTML_B64, decode } from './appData';
import { bootApp } from './appRuntime';

function showError(msg: string): void {
    let el = document.getElementById('boot-error');
    if (!el) {
        el = document.createElement('pre');
        el.id = 'boot-error';
        el.style.cssText = 'padding:16px;font:12px/1.5 monospace;white-space:pre-wrap;color:#6d2f27;background:#fbf8f1';
        document.body.appendChild(el);
    }
    el.textContent += msg + '\n';
}

(window as any).__wtlErr = showError;

window.addEventListener('error', (e) => {
    showError('error: ' + e.message + ' @ ' + (e.filename || '') + ':' + e.lineno + ':' + e.colno);
});
window.addEventListener('unhandledrejection', (e: any) => {
    showError('rejection: ' + String((e && e.reason && e.reason.stack) || (e && e.reason) || ''));
});

const root = document.getElementById('root') ?? document.body;
const _m0 = performance.now();
root.innerHTML = decode(APP_HTML_B64);
(window as any).__wtlInject = Math.round(performance.now() - _m0);

try {
    bootApp();
} catch (err) {
    showError(String((err as Error)?.stack || err));
    throw err;
}
