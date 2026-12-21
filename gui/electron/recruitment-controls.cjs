// Implementation: Astra 6.2. Native owner selection, deliberately not an assistant tool.
const path = require('node:path');
const fs = require('node:fs');
const { createHash } = require('node:crypto');

const JOB_ID = /^[A-Za-z0-9_-]{8,80}$/;
const SHA256 = /^[a-f0-9]{64}$/;

async function selectedDigest(file) {
  const sizeLimit = 20 * 1024 * 1024;
  const info = await fs.promises.lstat(file);
  if (!info.isFile() || info.size > sizeLimit) throw Error('Select one local DOCX résumé no larger than 20 MiB.');
  const real = await fs.promises.realpath(file);
  if (real.replaceAll('\\', '/').startsWith('//')) throw Error('Select one local DOCX résumé.');
  const hash = createHash('sha256');
  let total = 0;
  for await (const chunk of fs.createReadStream(real)) {
    total += chunk.length;
    if (total > sizeLimit) throw Error('Selected résumé exceeds 20 MiB.');
    hash.update(chunk);
  }
  return hash.digest('hex');
}

function bindRecruitmentControls({ ipcMain, dialog, getMainWindow, viewUrl, request, hashFile = selectedDigest }) {
  let preparing = false;
  function trusted(event) {
    const win = getMainWindow();
    const frame = event.senderFrame;
    if (!win || event.sender !== win.webContents || !frame || frame !== win.webContents.mainFrame
      || frame.url.split('#', 1)[0] !== viewUrl) {
      throw Error('Open the private recruitment view in the desktop app.');
    }
    return win;
  }

  function rolePath(jobId) {
    if (typeof jobId !== 'string' || !JOB_ID.test(jobId)) throw Error('Select a stored role.');
    return '/v1/owner-recruitment/roles/' + jobId;
  }

  ipcMain.handle('recruitment:roles', async (event) => {
    trusted(event);
    return request('GET', '/v1/owner-recruitment/roles');
  });

  ipcMain.handle('recruitment:coverage', async (event, jobId) => {
    trusted(event);
    return request('GET', rolePath(jobId));
  });

  ipcMain.handle('recruitment:prepare', async (event, jobId, reviewedRole) => {
    const win = trusted(event);
    const selectedRole = rolePath(jobId);
    if (typeof reviewedRole !== 'string' || !SHA256.test(reviewedRole)) throw Error('Review the current role first.');
    if (preparing) return { status: 'busy', unresolved_count: 0, submitted: false };
    preparing = true;
    try {
      const role = await request('GET', selectedRole);
      if (!role || role.id !== jobId || role.role_fingerprint !== reviewedRole) {
        throw Error('The stored role changed. Review the current role first.');
      }
      const choice = await dialog.showOpenDialog(win, {
        title: 'Select a résumé for the private draft',
        properties: ['openFile'],
        filters: [{ name: 'Word document', extensions: ['docx'] }],
      });
      if (choice.canceled || choice.filePaths.length !== 1) {
        return { status: 'cancelled', unresolved_count: 0, submitted: false };
      }
      const resumePath = choice.filePaths[0];
      if (!path.isAbsolute(resumePath) || resumePath.replaceAll('\\', '/').startsWith('//')
        || path.extname(resumePath).toLowerCase() !== '.docx') {
        throw Error('Select one local DOCX résumé.');
      }
      const resumeDigest = await hashFile(resumePath);
      if (!SHA256.test(resumeDigest)) throw Error('Selected résumé could not be verified.');
      // User reviews stored identity and file name in a native dialog. The renderer
      // can neither supply a path nor silently approve this action.
      const approval = await dialog.showMessageBox(win, {
        type: 'question', buttons: ['Cancel', 'Prepare Draft'], defaultId: 0, cancelId: 0,
        message: 'Prepare a private draft for this role?',
        detail: [role.title, role.company, path.basename(resumePath),
          'Nothing will be uploaded, filled in a browser, or submitted.'].join('\n'),
      });
      if (approval.response !== 1) return { status: 'cancelled', unresolved_count: 0, submitted: false };
      if (trusted(event) !== win) throw Error('The desktop window changed. Review the selection again.');
      return await request('POST', '/v1/owner-recruitment/prepare', {
        job_id: jobId, role_fingerprint: role.role_fingerprint, resume_path: resumePath, resume_sha256: resumeDigest,
      });
    } finally {
      preparing = false;
    }
  });
}

module.exports = { bindRecruitmentControls };
