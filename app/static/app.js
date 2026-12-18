// Every page works without this file. It only makes a few things smoother.

// Folder menu on small screens
const menuButton = document.querySelector(".menu-button");
if (menuButton) {
  const rail = document.querySelector(".rail");
  rail.classList.add("collapsible");
  menuButton.addEventListener("click", () => {
    const open = rail.classList.toggle("open");
    menuButton.setAttribute("aria-expanded", open);
  });
}

// Filters apply as soon as they change
for (const form of document.querySelectorAll("[data-autosubmit]")) {
  form.querySelector(".apply").hidden = true;
  form.addEventListener("change", () => form.requestSubmit());
}

// Upload: list the chosen files and show progress
const form = document.querySelector("[data-upload]");
if (form) {
  const input = form.querySelector("#files");
  const title = form.querySelector("#title");
  const drop = form.querySelector(".drop");
  const list = form.querySelector("[data-chosen]");
  const errorBox = form.querySelector("[data-error]");
  const submit = form.querySelector("[data-submit]");
  const progress = form.querySelector("[data-progress]");
  const maxBytes = Number(form.dataset.maxBytes);

  const showError = (message) => {
    errorBox.textContent = message;
    errorBox.hidden = !message;
    if (message) errorBox.scrollIntoView({ block: "nearest" });
  };
  const size = (n) => n < 1048576 ? `${Math.max(1, Math.round(n / 1024))} KB` : `${(n / 1048576).toFixed(1)} MB`;
  const tooLarge = () => [...input.files].reduce((sum, f) => sum + f.size, 0) > maxBytes;

  input.addEventListener("change", () => {
    list.replaceChildren(...[...input.files].map((file) => {
      const item = document.createElement("li");
      const name = document.createElement("span");
      const bytes = document.createElement("span");
      name.textContent = file.name;
      bytes.textContent = size(file.size);
      item.append(name, bytes);
      return item;
    }));
    title.disabled = input.files.length > 1;
    showError(tooLarge() ? `Those files are over ${size(maxBytes)} in total. Choose fewer or smaller files.` : "");
  });

  for (const type of ["dragenter", "dragover"]) drop.addEventListener(type, () => drop.classList.add("over"));
  for (const type of ["dragleave", "drop"]) drop.addEventListener(type, () => drop.classList.remove("over"));

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (tooLarge()) return;
    const bar = progress.querySelector("progress");
    const label = progress.querySelector("span");
    const finish = (message) => {
      submit.disabled = false;
      progress.hidden = true;
      showError(message);
    };
    showError("");
    submit.disabled = true;
    progress.hidden = false;
    bar.value = 0;
    label.textContent = "Uploading";

    const request = new XMLHttpRequest();
    request.open("POST", form.action);
    request.setRequestHeader("Accept", "application/json");
    request.responseType = "json";
    request.upload.addEventListener("progress", (e) => {
      if (!e.lengthComputable) return;
      bar.value = Math.round((e.loaded / e.total) * 100);
      label.textContent = bar.value < 100 ? `Uploading, ${bar.value}%` : "Saving";
    });
    request.addEventListener("load", () => {
      if (request.response?.redirect) window.location.assign(request.response.redirect);
      else finish(request.response?.error || "The upload did not finish. Log in again, then retry.");
    });
    request.addEventListener("error", () => finish("The server could not be reached. Check the connection and try again."));
    request.send(new FormData(form));
  });
}
