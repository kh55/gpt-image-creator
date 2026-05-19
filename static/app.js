const form = document.getElementById("gen-form");
const submitBtn = document.getElementById("submit");
const errorBox = document.getElementById("error");
const resultBox = document.getElementById("result");
const galleryBox = document.getElementById("gallery");

function showError(msg) {
  errorBox.textContent = msg;
  errorBox.classList.remove("hidden");
}

function clearError() {
  errorBox.textContent = "";
  errorBox.classList.add("hidden");
}

function createCard(entry) {
  const card = document.createElement("div");
  card.className = "card";

  entry.files.forEach((f) => {
    const url = "/images/" + encodeURIComponent(f);
    const a = document.createElement("a");
    a.href = url;
    a.target = "_blank";
    a.rel = "noopener";
    const img = document.createElement("img");
    img.src = url;
    img.alt = "generated";
    a.appendChild(img);
    card.appendChild(a);
  });

  const meta = document.createElement("div");
  meta.className = "meta";
  meta.textContent =
    entry.prompt +
    " — " +
    entry.size +
    " / " +
    entry.quality +
    " / " +
    entry.created_at;
  card.appendChild(meta);
  return card;
}

async function loadGallery() {
  try {
    const res = await fetch("/api/gallery");
    if (!res.ok) return;
    const entries = await res.json();
    galleryBox.replaceChildren(...entries.map(createCard));
  } catch (e) {
    /* ギャラリー取得失敗は致命的でないため無視 */
  }
}

form.addEventListener("submit", async (ev) => {
  ev.preventDefault();
  clearError();
  submitBtn.disabled = true;
  submitBtn.textContent = "生成中…";
  try {
    const res = await fetch("/api/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        prompt: document.getElementById("prompt").value,
        size: document.getElementById("size").value,
        quality: document.getElementById("quality").value,
        n: Number(document.getElementById("n").value) || 1,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      showError(data.error || "生成に失敗しました");
    } else {
      resultBox.replaceChildren(createCard(data));
      await loadGallery();
    }
  } catch (e) {
    showError("通信に失敗しました。再試行してください");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "生成";
  }
});

loadGallery();
