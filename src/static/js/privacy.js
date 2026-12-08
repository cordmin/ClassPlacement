// 방침과 라이선스는 프로그램에 포함된 파일로 오프라인에서도 읽을 수 있다.
async function openDoc(title, file, installedName) {
  const dialog = document.getElementById("privacyDialog");
  const body = document.getElementById("privacyBody");
  document.getElementById("privacyTitle").textContent = title;
  if (!dialog.open) dialog.showModal();
  if (body.dataset.loaded === file) return;
  delete body.dataset.loaded;
  body.classList.toggle("privacy-rendered", file === "/privacy.md");
  body.textContent = `${title}을(를) 불러오는 중…`;
  body.scrollTop = 0;
  try {
    const response = await fetch(file);
    if (!response.ok) throw new Error();
    const content = await response.text();
    if (file === "/privacy.md") {
      // GitHub에서 표로 표시되는, 프로그램에 포함된 HTML 문서다.
      const policy = new DOMParser().parseFromString(content, "text/html");
      for (const link of policy.querySelectorAll("a")) {
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      }
      body.replaceChildren(...policy.body.childNodes);
    } else {
      body.textContent = content;
    }
    body.dataset.loaded = file;
  } catch {
    body.textContent = `불러오지 못했습니다. 창을 닫고 다시 열어 주십시오. 설치 폴더의 ${installedName}에서도 확인할 수 있습니다.`;
  }
}
const openPrivacy = () => openDoc("개인정보 처리방침", "/privacy.md", "개인정보처리방침.rtf");
const openLicense = () => openDoc("오픈소스 라이선스", "/licenses.txt", "오픈소스라이선스.txt");

document.getElementById("privacyDialog").addEventListener("keydown", e => e.stopPropagation());
