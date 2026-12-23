// Implementation: Astra 6.2. Reject unpinned Electron Builder before installation or execution.
const fs = require('node:fs');
const path = require('node:path');

const gui = path.join(__dirname, '..', 'gui');
const project = JSON.parse(fs.readFileSync(path.join(gui, 'package.json'), 'utf8'));
const lock = JSON.parse(fs.readFileSync(path.join(gui, 'package-lock.json'), 'utf8'));
const version = project.devDependencies?.['electron-builder'];
const pinned = lock.packages?.['node_modules/electron-builder'];
if (!/^\d+\.\d+\.\d+$/.test(version || '') || !pinned || version !== pinned.version
  || !/^sha512-[A-Za-z0-9+/=]+$/.test(pinned.integrity || '')) {
  console.error('Release blocked: add a reviewed exact Electron Builder version and its SHA512 integrity to the lockfile.');
  process.exitCode = 1;
} else if (process.argv.includes('--installed')) {
  let installed = {};
  try {
    installed = JSON.parse(fs.readFileSync(path.join(gui, 'node_modules', 'electron-builder', 'package.json'), 'utf8'));
  } catch { /* Fail closed without downloading. */ }
  if (installed.version !== version) {
    console.error('Release blocked: install the exact reviewed locked dependencies with npm ci first.');
    process.exitCode = 1;
  }
}
