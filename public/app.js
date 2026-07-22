const state = { view: "albums", catalog: { albums: [], artists: [], songs: [] }, editing: null };
const collection = document.querySelector("#collection");
const statusBox = document.querySelector("#status");
const search = document.querySelector("#search");
const editor = document.querySelector("#editor");
const form = document.querySelector("#editor-form");
const fields = document.querySelector("#form-fields");
const formError = document.querySelector("#form-error");

const escapeHtml = (value = "") => String(value).replace(/[&<>'"]/g, char => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", '"': "&quot;"
})[char]);

const artistName = id => state.catalog.artists.find(item => item.id === id)?.name || "Unknown artist";
const songName = id => state.catalog.songs.find(item => item.id === id)?.title || "Unknown song";
const formatDuration = seconds => `${Math.floor((seconds || 0) / 60)}:${String((seconds || 0) % 60).padStart(2, "0")}`;

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) }
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.error || `Request failed (${response.status})`);
  }
  return response.status === 204 ? null : response.json();
}

async function loadCatalog() {
  statusBox.textContent = "Setting the needle…";
  collection.innerHTML = "";
  try {
    state.catalog = await api("/api/catalog");
    document.querySelector("#album-count").textContent = state.catalog.albums.length;
    document.querySelector("#artist-count").textContent = state.catalog.artists.length;
    document.querySelector("#song-count").textContent = state.catalog.songs.length;
    render();
  } catch (error) {
    statusBox.textContent = error.message;
  }
}

function albumArtist(album) {
  const ids = new Set((album.tracklist || []).map(track =>
    state.catalog.songs.find(song => song.id === track.song_id)?.artist_id
  ).filter(Boolean));
  if (ids.size > 1) return "Various artists";
  return ids.size ? artistName([...ids][0]) : "Artist not set";
}

function cardMarkup(item, index) {
  let meta = "";
  let detail = "";
  if (state.view === "albums") {
    meta = item.year || "Year unknown";
    detail = `${escapeHtml(albumArtist(item))} · ${(item.tracklist || []).length} tracks`;
  } else if (state.view === "artists") {
    meta = item.country || "Origin unknown";
    const count = state.catalog.songs.filter(song => song.artist_id === item.id).length;
    detail = `${count} ${count === 1 ? "song" : "songs"} · Active ${item.year || "year unknown"}`;
  } else {
    meta = formatDuration(item.duration);
    detail = `${escapeHtml(artistName(item.artist_id))} · ${(item.album_ids || []).length} albums`;
  }
  const title = item.title || item.name || "Untitled";
  return `<article class="card">
    <div>
      <div class="card-index"><span>${String(index + 1).padStart(2, "0")}</span><span>${escapeHtml(meta)}</span></div>
      <h3>${escapeHtml(title)}</h3><p>${detail}</p>
    </div>
    <div class="card-actions">
      <button type="button" data-edit="${escapeHtml(item.id)}">Edit details</button>
      <button class="delete" type="button" data-delete="${escapeHtml(item.id)}">Remove</button>
    </div>
  </article>`;
}

function render() {
  const term = search.value.trim().toLowerCase();
  const items = [...state.catalog[state.view]]
    .filter(item => (item.title || item.name || "").toLowerCase().includes(term))
    .sort((a, b) => (a.title || a.name || "").localeCompare(b.title || b.name || ""));
  statusBox.textContent = items.length ? "" : term ? "No matching entries found." : `No ${state.view} yet. Add the first one.`;
  collection.innerHTML = items.map(cardMarkup).join("");
}

function optionList(items, selected, labelKey = "title") {
  return items.map(item => `<option value="${escapeHtml(item.id)}" ${item.id === selected ? "selected" : ""}>${escapeHtml(item[labelKey] || "Untitled")}</option>`).join("");
}

function checks(items, selectedIds, name, labelKey = "title") {
  if (!items.length) return '<span class="form-error">Add entries in this category first.</span>';
  return `<div class="check-list">${items.map(item => `<label><input type="checkbox" name="${name}" value="${escapeHtml(item.id)}" ${selectedIds.includes(item.id) ? "checked" : ""}> ${escapeHtml(item[labelKey] || "Untitled")}</label>`).join("")}</div>`;
}

function field(label, name, value = "", type = "text", attrs = "") {
  return `<div class="field"><label for="field-${name}">${label}</label><input id="field-${name}" name="${name}" type="${type}" value="${escapeHtml(value ?? "")}" ${attrs}></div>`;
}

function openEditor(item = null) {
  state.editing = item;
  formError.textContent = "";
  const singular = state.view.slice(0, -1);
  document.querySelector("#form-eyebrow").textContent = item ? "Update the catalog" : "New entry";
  document.querySelector("#form-title").textContent = `${item ? "Edit" : "Add"} ${singular}`;

  if (state.view === "albums") {
    const trackIds = (item?.tracklist || []).sort((a, b) => a.order - b.order).map(track => track.song_id);
    fields.innerHTML = field("Album title", "title", item?.title, "text", "required maxlength=120") +
      field("Release year", "year", item?.year, "number", "min=0 max=9999") +
      field("Genre", "genre", item?.genre, "text", "maxlength=80") +
      `<div class="field"><label>Songs on this album</label>${checks(state.catalog.songs, trackIds, "tracklist")}</div>`;
  } else if (state.view === "artists") {
    fields.innerHTML = field("Artist name", "name", item?.name, "text", "required maxlength=120") +
      field("Country", "country", item?.country, "text", "maxlength=80") +
      field("Active since", "year", item?.year, "number", "min=0 max=9999");
  } else {
    fields.innerHTML = field("Song title", "title", item?.title, "text", "required maxlength=120") +
      `<div class="field"><label for="field-artist_id">Artist</label><select id="field-artist_id" name="artist_id"><option value="">Unknown artist</option>${optionList(state.catalog.artists, item?.artist_id, "name")}</select></div>` +
      field("Duration in seconds", "duration", item?.duration || 0, "number", "required min=0") +
      `<div class="field"><label>Appears on albums</label>${checks(state.catalog.albums, item?.album_ids || [], "album_ids")}</div>`;
  }
  editor.showModal();
}

function formPayload() {
  const data = new FormData(form);
  if (state.view === "albums") return {
    title: data.get("title"), year: data.get("year"), genre: data.get("genre"),
    tracklist: data.getAll("tracklist").map((song_id, index) => ({ song_id, order: index + 1 }))
  };
  if (state.view === "artists") return { name: data.get("name"), country: data.get("country"), year: data.get("year") };
  return { title: data.get("title"), artist_id: data.get("artist_id"), duration: data.get("duration"), album_ids: data.getAll("album_ids") };
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  formError.textContent = "";
  const submit = form.querySelector('[type="submit"]');
  submit.disabled = true;
  submit.textContent = "Saving…";
  try {
    const url = state.editing ? `/api/${state.view}/${state.editing.id}` : `/api/${state.view}`;
    await api(url, { method: state.editing ? "PUT" : "POST", body: JSON.stringify(formPayload()) });
    editor.close();
    await loadCatalog();
  } catch (error) {
    formError.textContent = error.message;
  } finally {
    submit.disabled = false;
    submit.textContent = "Save entry";
  }
});

function confirmDelete(item) {
  const dialog = document.querySelector("#confirm-dialog");
  document.querySelector("#confirm-copy").textContent = `“${item.title || item.name}” will be removed from your collection.`;
  dialog.showModal();
  return new Promise(resolve => {
    dialog.querySelectorAll("[data-confirm]").forEach(button => button.onclick = () => {
      dialog.close(); resolve(button.dataset.confirm === "true");
    });
  });
}

document.querySelectorAll(".tab").forEach(tab => tab.addEventListener("click", () => {
  state.view = tab.dataset.view;
  document.querySelectorAll(".tab").forEach(item => item.classList.toggle("active", item === tab));
  search.value = "";
  search.placeholder = `Search ${state.view}…`;
  document.querySelector("#add-button").textContent = `+ Add ${state.view.slice(0, -1)}`;
  render();
}));

collection.addEventListener("click", async event => {
  const editId = event.target.dataset.edit;
  const deleteId = event.target.dataset.delete;
  const id = editId || deleteId;
  if (!id) return;
  const item = state.catalog[state.view].find(record => record.id === id);
  if (editId) return openEditor(item);
  if (await confirmDelete(item)) {
    try { await api(`/api/${state.view}/${id}`, { method: "DELETE" }); await loadCatalog(); }
    catch (error) { statusBox.textContent = error.message; }
  }
});

document.querySelector("#add-button").addEventListener("click", () => openEditor());
document.querySelectorAll("[data-close]").forEach(button => button.addEventListener("click", () => editor.close()));
search.addEventListener("input", render);
loadCatalog();
