// node tests/test_ui_feedback.cjs
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const elements = new Map(), listeners = new Map(), notices = [], requests = [];
let updateResponse = { status: 'latest' };
function element(id) {
  if (!elements.has(id)) {
    const classes = new Set();
    elements.set(id, {
      textContent: '', innerHTML: '', disabled: false, hidden: false,
      classList: {
        add: name => classes.add(name),
        remove: name => classes.delete(name),
        contains: name => classes.has(name),
        toggle(name) {
          if (classes.delete(name)) return false;
          classes.add(name);
          return true;
        },
      },
      focus() {}, addEventListener() {}, replaceChildren(...items) { this.children = items; },
      showModal() { this.open = true; }, close() { this.open = false; },
    });
  }
  return elements.get(id);
}
const context = vm.createContext({
  document: {
    getElementById: element,
    body: element('body'),
    querySelector: selector => selector.includes('dialog[open]')
      ? ['aboutDialog', 'updateDialog'].map(element).find(dialog => dialog.open) ?? null : null,
    createElement: () => ({}),
    addEventListener(type, handler) {
      if (!listeners.has(type)) listeners.set(type, []);
      listeners.get(type).push(handler);
    },
  },
  toast: (...args) => notices.push(args),
  api: async url => { requests.push(url); return updateResponse; },
  HOMONYM_REASON: '동명이인',
  S: {
    classData: [['가상학생']], studentList: [{ 반: '1', 번호: '1', 이름: '가상학생' }],
    fullResult: [{ 기존반: '1', 기존번호: '1', 이름: '가상학생', 배정학급: '1반' }],
    stats: [{ 학급: '1반', 총원: 1, 남: 1, 여: 0, 평균: 80 }],
    sepData: [], joinData: [], scoreGap: 5,
  },
});
for (const name of ['result.js', 'updates.js', 'board.js']) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../src/static/js', name), 'utf8'), context);
}

(async () => {
  function pressKey(key, repeat = false) {
    let prevented = false;
    for (const handle of listeners.get('keydown')) {
      handle({ key, repeat, preventDefault() { prevented = true; } });
    }
    return prevented;
  }
  const pressF1 = repeat => pressKey('F1', repeat);

  assert.equal(pressF1(), false, 'F1 stays scoped to the manual board');
  element('page-manual').classList.add('active');
  assert.equal(pressF1(), true);
  assert.equal(element('body').classList.contains('manual-show-scores'), true);
  assert.equal(element('manualScoreHint').textContent, '그룹 표시');
  assert.equal(pressF1(true), true, 'Holding F1 suppresses the browser shortcut without toggling back');
  assert.equal(element('body').classList.contains('manual-show-scores'), true);
  assert.equal(pressF1(), true);
  assert.equal(element('body').classList.contains('manual-show-scores'), false);
  assert.equal(element('manualScoreHint').textContent, '성적 표시');

  const drawn = [];
  context.renderBoard = classes => drawn.push(classes);   // 판 다시 그리기만 확인
  assert.equal(pressKey('F2'), true);
  assert.equal(element('manualSortHint').textContent, '번호순 정렬');
  assert.deepEqual(drawn, [context.S.classData], 'F2 redraws the board in score order');
  assert.equal(pressKey('F2', true), true);
  assert.equal(drawn.length, 1, 'Holding F2 does not flip back and forth');
  pressKey('F2');
  assert.equal(element('manualSortHint').textContent, '성적순 정렬');
  assert.equal(drawn.length, 2);

  context.runVerify();
  assert.equal(notices.length, 0, 'Entering the page should not show a recheck toast');
  assert.match(element('vfHead').innerHTML, /통과 7개/);
  // Change the actual input: a recheck must recompute, not just display a toast.
  context.S.fullResult = [];
  context.runVerify(true);
  assert.match(element('vfHead').innerHTML, /검토 1개/);
  assert.equal(notices.at(-1)[0], '다시 검사를 완료하였습니다');

  element('appVersion').textContent = 'v3.1.2';
  context.openAbout();
  const noticeCount = notices.length;
  const checkingLatest = context.checkUpdate(true);
  assert.equal(element('aboutCheckUpdate').disabled, true);
  assert.match(element('aboutUpdateStatus').textContent, /확인하는 중/);
  await checkingLatest;
  assert.equal(element('aboutDialog').open, true);
  assert.equal(element('aboutCheckUpdate').disabled, false);
  assert.match(element('aboutUpdateStatus').textContent, /최신 버전/);
  assert.equal(element('aboutUpdateDetails').hidden, true);

  let resolveUpdate;
  updateResponse = new Promise(resolve => { resolveUpdate = resolve; });
  const requestCount = requests.length;
  const automaticCheck = context.checkUpdate();
  const manualCheck = context.checkUpdate(true);
  resolveUpdate({ available: true, current: 'v3.1.2', version: 'v3.1.3', notes: ['새 기능'] });
  await Promise.all([automaticCheck, manualCheck]);
  assert.equal(requests.length, requestCount + 1, 'Overlapping checks share one request');
  assert.equal(element('aboutDialog').open, true);
  assert.equal(element('updateDialog').open, undefined);
  assert.match(element('aboutUpdateStatus').textContent, /v3\.1\.3/);
  assert.equal(element('aboutUpdateDetails').hidden, false);
  element('aboutUpdateDetails').onclick();
  assert.equal(element('updateDialog').open, true);
  assert.equal(element('updTo').textContent, 'v3.1.3');
  element('updateDialog').close();
  assert.equal(element('aboutDialog').open, true);

  updateResponse = { status: 'error' };
  await context.checkUpdate(true);
  assert.match(element('aboutUpdateStatus').textContent, /인터넷 연결/);
  assert.equal(element('aboutUpdateDetails').hidden, true);
  assert.equal(notices.length, noticeCount, 'Manual update results stay in the dialog');

  updateResponse = { status: 'development' };
  await context.checkUpdate(true);
  element('aboutUpdateDetails').onclick();
  assert.equal(element('updTo').textContent, '새 버전');
  assert.equal(element('updPreview').hidden, false);
  await element('updOk').onclick();
  assert.ok(requests.every(url => url === '/api/update/check'), 'Preview must never call the install endpoint');
  assert.equal(element('aboutDialog').open, true);
  console.log('F1 display toggle, F2 sort toggle, recheck, and in-dialog update checks: OK');
})().catch(error => { console.error(error); process.exitCode = 1; });
