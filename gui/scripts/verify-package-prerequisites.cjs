// Astra, exact served model unknown. Read only package admission; no installation.
'use strict';
const fs=require('node:fs'); const path=require('node:path');
const root=path.resolve(__dirname,'..');
const read=(n)=>JSON.parse(fs.readFileSync(path.join(root,n),'utf8'));
const need=(ok,message)=>{if(!ok)throw new Error(message)};
try {
 const pkg=read('package.json'), lock=read('package-lock.json');
 const version=pkg.devDependencies?.['electron-builder'];
 need(typeof version==='string' && /^[0-9]+\.[0-9]+\.[0-9]+$/.test(version),'Package HOLD: electron-builder has no exact declared version. Review and lock the toolchain before packaging.');
 need(lock.packages?.['node_modules/electron-builder']?.version===version,'Package HOLD: electron-builder lock mismatch.');
 need(read('node_modules/electron-builder/package.json').version===version,'Package HOLD: installed electron-builder differs from lock.');
 need(fs.existsSync(path.join(root,'only-cli-runtime','node_modules','@only-cli','oc','src','cli.js')),'Package HOLD: exact reviewed only-cli runtime missing.');
 need(fs.existsSync(path.join(root,'build','icon.png')) && fs.existsSync(path.join(root,'build','icon.ico')),'Package HOLD: icon assets missing.');
 if(process.platform==='win32')need(fs.existsSync(path.join(root,'..','python-runtime','tzdata')),'Package HOLD: verified Windows timezone runtime missing.');
 console.log('Local package prerequisites identified; dependency and artifact security acceptance remain required.');
} catch (e) {console.error(String(e.message||e));process.exitCode=2;}
