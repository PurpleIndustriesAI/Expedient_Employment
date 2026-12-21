const { test } = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { bindRecruitmentControls } = require('./recruitment-controls.cjs');

function fixture({ choice, answer } = {}) {
  const handlers = new Map();
  const calls = [];
  const opened = [];
  const confirmed = [];
  const trusted = { url: 'file:///review/index.html#resume-matcher' };
  const win = { webContents: { mainFrame: trusted } };
  const event = { sender: win.webContents, senderFrame: trusted };
  const role = { id: 'fixture-role', title: 'Fixture title', company: 'Synthetic employer', role_fingerprint: 'b'.repeat(64) };
  const file = path.resolve('selected-fixture.docx');
  bindRecruitmentControls({
    ipcMain: { handle: (key, fn) => handlers.set(key, fn) },
    getMainWindow: () => win,
    viewUrl: 'file:///review/index.html',
    hashFile: async (selected) => { assert.equal(selected, file); return 'd'.repeat(64); },
    dialog: {
      async showOpenDialog(_win, options) {
        opened.push(options);
        return choice || { canceled: false, filePaths: [file] };
      },
      async showMessageBox(_win, options) {
        confirmed.push(options);
        return { response: answer ?? 1 };
      },
    },
    async request(method, route, payload) {
      calls.push({ method, route, payload });
      return method === 'GET' ? role : { status: 'awaiting_review', unresolved_count: 0, submitted: false };
    },
  });
  return { handlers, calls, opened, confirmed, event, file };
}

test('explicit Native file and role confirmation use only the direct packet route', async () => {
  const f = fixture();
  const result = await f.handlers.get('recruitment:prepare')(f.event, 'fixture-role', 'b'.repeat(64), 'renderer-file.docx');
  assert.equal(result.submitted, false);
  assert.equal(f.opened.length, 1);
  assert.equal(f.confirmed[0].defaultId, 0);
  assert.match(f.confirmed[0].detail, /Synthetic employer/);
  assert.deepEqual(f.calls[1], {
    method: 'POST', route: '/v1/owner-recruitment/prepare',
    payload: { job_id: 'fixture-role', role_fingerprint: 'b'.repeat(64), resume_path: f.file, resume_sha256: 'd'.repeat(64) },
  });
  assert.ok(!('resume_path' in result));
});

test('declined picker or confirmation never writes', async () => {
  for (const opts of [{ choice: { canceled: true, filePaths: [] } }, { answer: 0 }]) {
    const f = fixture(opts);
    const result = await f.handlers.get('recruitment:prepare')(f.event, 'fixture-role', 'b'.repeat(64));
    assert.equal(result.status, 'cancelled');
    assert.ok(f.calls.every((item) => item.method === 'GET'));
  }
});

test('foreign frame and malformed selection stop before dialog and service use', async () => {
  const f = fixture();
  await assert.rejects(() => f.handlers.get('recruitment:prepare')({
    ...f.event, senderFrame: { url: 'https://fixture.example.test' },
  }, 'fixture-role'), /desktop app/);
  await assert.rejects(() => f.handlers.get('recruitment:coverage')(f.event, '../not-a-role'), /stored role/);
  assert.equal(f.calls.length, 0);
  await assert.rejects(() => f.handlers.get('recruitment:prepare')(f.event, 'fixture-role', 'a'.repeat(64)), /changed/);
  assert.ok(f.calls.every((item) => item.method === 'GET'));
  assert.equal(f.opened.length, 0);
});
