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
// 화면 스크립트는 전역을 같이 써서, 같은 이름의 함수를 두 번 만들면 뒤에 읽힌 것이 앞의 것을 덮어씀
// (수동 편성 메뉴의 toggleDrop 이 기초 편성 그룹 드롭다운을 멈췄던 일)
const jsDir = path.join(__dirname, '../src/static/js'), owners = new Map();
for (const file of fs.readdirSync(jsDir).filter(f => f.endsWith('.js'))) {
  for (const [, fn] of fs.readFileSync(path.join(jsDir, file), 'utf8').matchAll(/^(?:async\s+)?function\s+(\w+)/gm)) {
    assert.ok(!owners.has(fn), `${fn}() is defined in both ${owners.get(fn)} and ${file}`);
    owners.set(fn, file);
  }
}

for (const name of ['result.js', 'updates.js', 'board.js']) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../src/static/js', name), 'utf8'), context);
}

(async () => {
  // 표시·정렬 고르기: 고른 표시는 body 클래스로, 고른 정렬은 판을 다시 그림
  function option(dropId, v) {
    const opt = { dataset: { v, label: `${v} 라벨` }, classList: { toggle() {} } };
    const drop = { id: dropId, label: { textContent: '' }, classList: element(dropId).classList,
      querySelectorAll: () => [opt], querySelector: () => drop.label };
    opt.closest = () => drop;
    return opt;
  }
  context.pickBoardMenu(option('showDrop', 'score'));
  assert.equal(element('body').classList.contains('manual-show-scores'), true);
  context.pickBoardMenu(option('showDrop', 'group'));
  assert.equal(element('body').classList.contains('manual-show-scores'), false);

  const drawn = [];
  context.renderBoard = classes => drawn.push(classes);   // 판 다시 그리기만 확인
  const sortOpt = option('sortDrop', 'gender');
  element('sortDrop').classList.add('open');
  context.pickBoardMenu(sortOpt);
  assert.deepEqual(drawn, [context.S.classData], 'Picking a sort redraws the board');
  assert.equal(sortOpt.closest().label.textContent, 'gender 라벨');
  assert.equal(element('sortDrop').classList.contains('open'), false, 'Picking closes the menu');

  // 성적순은 높은 점수부터, 성별 성적순은 남학생 먼저 각각 성적순. 같은 점수면 번호순
  const row = (idx, 성별, 성적) => ({ idx, st: { 성별, 성적 } });
  const order = mode => context.orderRows([row(0, '여', 90), row(1, '남', 70), row(2, '남', 95), row(3, '여', 90), row(4, '남', 70)], mode).map(r => r.idx);
  assert.deepEqual(order('num'), [0, 1, 2, 3, 4]);
  assert.deepEqual(order('score'), [2, 0, 3, 1, 4]);
  assert.deepEqual(order('gender'), [2, 1, 4, 0, 3]);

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
  console.log('Display/sort menus, gender score order, recheck, and in-dialog update checks: OK');
})().catch(error => { console.error(error); process.exitCode = 1; });
