// 자동 업데이트: 켤 때 GitHub 에 새 버전이 있는지 보고, 있으면 받을지 묻는다.
// [나중에]를 눌러도 타이틀바의 [업데이트] 버튼으로 다시 열 수 있다.
let pendingUpdate = null;
let displayedUpdate = null;
let updateCheck = null;
const updateDialog = document.getElementById("updateDialog");

function openAbout() {
  document.getElementById("aboutVersion").textContent = document.getElementById("appVersion").textContent;
  document.getElementById("aboutDialog").showModal();
}

document.getElementById("aboutDialog").addEventListener("keydown", e => e.stopPropagation());
updateDialog.addEventListener("keydown", e => e.stopPropagation());
updateDialog.addEventListener("cancel", e => {
  if (document.getElementById("updLater").disabled) e.preventDefault();
});

async function checkUpdate(manual = false) {
  const checkButton = document.getElementById("aboutCheckUpdate");
  const status = document.getElementById("aboutUpdateStatus");
  const details = document.getElementById("aboutUpdateDetails");
  if (manual) {
    if (checkButton.disabled) return;
    checkButton.disabled = true;
    document.getElementById("aboutUpdateResult").hidden = false;
    status.textContent = "새 버전을 확인하는 중입니다…";
    details.hidden = true;
  }
  updateCheck ??= api("/api/update/check").catch(() => ({ status: "error" })).finally(() => { updateCheck = null; });
  const res = await updateCheck;
  if (res.available) {
    pendingUpdate = res;
    document.getElementById("btnUpdate").hidden = false;
  }
  if (!manual) {
    if (res.available && !checkButton.disabled && !document.querySelector("dialog[open], .modal-overlay-bg.show")) {
      document.getElementById("tour").hidden = true;   // 가이드 투어보다 업데이트 질문을 먼저 보인다
      openUpdate();
    }
    return;
  }
  checkButton.disabled = false;
  if (res.available || res.status === "development") {
    const update = res.available ? res : {
      current: document.getElementById("appVersion").textContent, version: "새 버전", preview: true, notes: res.notes,
    };
    status.textContent = res.available ? `새 버전 ${res.version}이 있습니다.` : "개발 실행에서는 업데이트 안내를 미리 볼 수 있습니다.";
    details.textContent = res.available ? "업데이트 안내 보기" : "업데이트 미리보기";
    details.onclick = () => openUpdate(update);
    details.hidden = false;
  } else {
    status.textContent = res.status === "latest" ? "현재 최신 버전을 사용하고 있습니다."
      : "업데이트를 확인하지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주세요.";
  }
}

function setUpdateBusy(busy) {
  document.getElementById("updOk").disabled = document.getElementById("updLater").disabled = busy;
  document.getElementById("updBar").hidden = !busy;
}

function openUpdate(update = pendingUpdate) {
  if (!update || updateDialog.open) return;
  displayedUpdate = update;
  document.getElementById("updFrom").textContent = update.current;
  document.getElementById("updTo").textContent = update.version;
  const notes = (update.notes || []).slice(0, 5);   // 길면 앞의 5개만
  document.getElementById("updNotes").replaceChildren(...notes.map(t => Object.assign(document.createElement("li"), { textContent: t })));
  document.getElementById("updNotesBox").hidden = !notes.length;
  document.getElementById("updMsg").textContent = "작업한 내용은 자동 저장됩니다. 설치가 끝나면 프로그램이 자동 재시작됩니다.";
  document.getElementById("updOk").textContent = update.preview ? "확인" : "지금 업데이트";
  document.getElementById("updPreview").hidden = !update.preview;
  setUpdateBusy(false);
  updateDialog.showModal();
}

document.getElementById("updOk").onclick = async () => {
  if (displayedUpdate.preview) { updateDialog.close(); return; }
  setUpdateBusy(true);
  document.getElementById("updOk").textContent = "받는 중…";
  document.getElementById("updMsg").textContent = "새 버전을 받는 중입니다.\n받기가 끝나면 프로그램이 종료되고, 별도 창에서 설치 진행 상황을 안내합니다.";
  const r = await api("/api/update/install", "POST", { version: displayedUpdate.version }).catch(e => ({ ok: false, msg: e.message }));
  if (r.ok) return;   // 곧 창이 닫힌다
  setUpdateBusy(false);
  document.getElementById("updOk").textContent = "다시 시도";
  document.getElementById("updMsg").textContent = `업데이트를 시작하지 못했습니다.\n${r.msg || ""}`;
};
