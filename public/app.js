const state = { view: "albums", catalog: { albums: [], artists: [], songs: [] }, editing: null, editorToken: "" };
const collection = document.querySelector("#collection");
const statusBox = document.querySelector("#status");
const search = document.querySelector("#search");
const editor = document.querySelector("#editor");
const detailDialog = document.querySelector("#detail-dialog");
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
    headers: { "Content-Type": "application/json", ...(state.editorToken ? { Authorization: `Bearer ${state.editorToken}` } : {}), ...(options.headers || {}) }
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
    detail = `${count} ${count === 1 ? "song" : "songs"} · Active ${escapeHtml(item.year || "year unknown")}`;
  } else {
    meta = formatDuration(item.duration);
    detail = `${escapeHtml(artistName(item.artist_id))} · ${(item.album_ids || []).length} albums`;
  }
  const title = item.title || item.name || "Untitled";
  return `<article class="card" data-detail="${escapeHtml(item.id)}" tabindex="0" role="button" aria-label="View details for ${escapeHtml(title)}">
    <div>
      <div class="card-index"><span>${String(index + 1).padStart(2, "0")}</span><span>${escapeHtml(meta)}</span></div>
      <h3>${escapeHtml(title)}</h3><p>${detail}</p><p class="card-hint">View details →</p>
    </div>
    ${state.editorToken ? `<div class="card-actions">
      <button type="button" data-edit="${escapeHtml(item.id)}">Edit details</button>
      <button class="delete" type="button" data-delete="${escapeHtml(item.id)}">Remove</button>
    </div>` : ""}
  </article>`;
}

function detailList(items, emptyMessage) {
  if (!items.length) return `<p class="detail-empty">${escapeHtml(emptyMessage)}</p>`;
  return `<ul class="detail-list">${items.join("")}</ul>`;
}

function openDetails(item) {
  const title = item.title || item.name || "Untitled";
  document.querySelector("#detail-title").textContent = title;
  document.querySelector("#detail-eyebrow").textContent = state.view.slice(0, -1);
  const content = document.querySelector("#detail-content");

  if (state.view === "albums") {
    const tracks = [...(item.tracklist || [])].sort((a, b) => a.order - b.order).map(track => {
      const song = state.catalog.songs.find(entry => entry.id === track.song_id);
      return `<li><span>${escapeHtml(track.order)}. ${escapeHtml(song?.title || songName(track.song_id))}<br><small>${escapeHtml(artistName(song?.artist_id))}</small></span><span>${formatDuration(song?.duration)}</span></li>`;
    });
    content.innerHTML = `<dl class="detail-meta">
      <div><dt>Artist</dt><dd>${escapeHtml(albumArtist(item))}</dd></div>
      <div><dt>Release year</dt><dd>${escapeHtml(item.year || "Unknown")}</dd></div>
      <div><dt>Genre</dt><dd>${escapeHtml(item.genre || "Not specified")}</dd></div>
      <div><dt>Tracks</dt><dd>${(item.tracklist || []).length}</dd></div>
    </dl><section class="detail-section"><h3>Track list</h3>${detailList(tracks, "No songs have been added to this album.")}</section>`;
  } else if (state.view === "artists") {
    const songs = state.catalog.songs.filter(song => song.artist_id === item.id)
      .sort((a, b) => a.title.localeCompare(b.title))
      .map(song => `<li><span>${escapeHtml(song.title)}<br><small>${(song.album_ids || []).length} album${(song.album_ids || []).length === 1 ? "" : "s"}</small></span><span>${formatDuration(song.duration)}</span></li>`);
    content.innerHTML = `<dl class="detail-meta">
      <div><dt>Country</dt><dd>${escapeHtml(item.country || "Not specified")}</dd></div>
      <div><dt>Active since</dt><dd>${escapeHtml(item.year || "Unknown")}</dd></div>
      <div><dt>Songs</dt><dd>${songs.length}</dd></div>
    </dl><section class="detail-section"><h3>Songs</h3>${detailList(songs, "No songs are connected to this artist.")}</section>`;
  } else {
    const albums = (item.album_ids || []).map(id => state.catalog.albums.find(album => album.id === id)).filter(Boolean)
      .sort((a, b) => a.title.localeCompare(b.title))
      .map(album => `<li><span>${escapeHtml(album.title)}</span><span>${escapeHtml(album.year || "Year unknown")}</span></li>`);
    content.innerHTML = `<dl class="detail-meta">
      <div><dt>Artist</dt><dd>${escapeHtml(artistName(item.artist_id))}</dd></div>
      <div><dt>Duration</dt><dd>${formatDuration(item.duration)}</dd></div>
      <div><dt>Albums</dt><dd>${(item.album_ids || []).length}</dd></div>
    </dl><section class="detail-section"><h3>Appears on</h3>${detailList(albums, "This song is not connected to an album.")}</section>`;
  }

  document.querySelector("#detail-edit").onclick = () => {
    detailDialog.close();
    openEditor(item);
  };
  detailDialog.showModal();
}

function render() {
  const term = search.value.trim().toLowerCase();
  const items = [...state.catalog[state.view]]
    .filter(item => (item.title || item.name || "").toLowerCase().includes(term))
    .sort((a, b) => (a.title || a.name || "").localeCompare(b.title || b.name || ""));
  statusBox.textContent = items.length ? "" : term ? "No matching entries found." : `No ${state.view} yet.`;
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
  if (!state.editorToken) return;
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
  if (!id) {
    const card = event.target.closest("[data-detail]");
    if (card) openDetails(state.catalog[state.view].find(record => record.id === card.dataset.detail));
    return;
  }
  const item = state.catalog[state.view].find(record => record.id === id);
  if (editId) return openEditor(item);
  if (await confirmDelete(item)) {
    try { await api(`/api/${state.view}/${id}`, { method: "DELETE" }); await loadCatalog(); }
    catch (error) { statusBox.textContent = error.message; }
  }
});

collection.addEventListener("keydown", event => {
  if ((event.key === "Enter" || event.key === " ") && event.target.matches("[data-detail]")) {
    event.preventDefault();
    openDetails(state.catalog[state.view].find(record => record.id === event.target.dataset.detail));
  }
});

const ownerButton = document.querySelector("#owner-button");
function updateEditorMode() {
  ownerButton.textContent = state.editorToken ? "Lock editing" : "Owner edit access";
  document.querySelector("#add-button").hidden = !state.editorToken;
  document.querySelector("#detail-edit").hidden = !state.editorToken;
  render();
}
ownerButton.addEventListener("click", async () => {
  if (state.editorToken) {
    state.editorToken = "";
    updateEditorMode();
    return;
  }
  document.querySelector("#owner-dialog").showModal();
});
document.querySelector("#owner-form").addEventListener("submit", async event => {
  event.preventDefault();
  const input = document.querySelector("#owner-token");
  const token = input.value;
  input.value = "";
  document.querySelector("#owner-dialog").close();
  try {
    if (!(await api("/api/editor", { headers: { Authorization: `Bearer ${token}` } })).authorized) throw new Error("Owner editing is not configured or the token is incorrect.");
    state.editorToken = token;
    updateEditorMode();
  } catch (error) {
    state.editorToken = "";
    updateEditorMode();
    statusBox.textContent = error.message;
  }
});
document.querySelector("#add-button").addEventListener("click", () => openEditor());
document.querySelectorAll("[data-close]").forEach(button => button.addEventListener("click", () => editor.close()));
document.querySelectorAll("[data-detail-close]").forEach(button => button.addEventListener("click", () => detailDialog.close()));
search.addEventListener("input", render);
loadCatalog();
