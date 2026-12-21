/* Pflanzenpflege species search card: suggestions, live search, preview. */
const MAX_LOCAL = 50;

class PflanzenpflegeSearchCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._root) {
      this._build();
      this._load();
    }
  }

  getCardSize() {
    return 6;
  }

  _build() {
    this._suggestions = [];
    this._used = new Set();
    this._remote = [];
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        input { width: 100%; box-sizing: border-box; padding: 10px; font-size: 16px;
          border-radius: 8px; border: 1px solid var(--divider-color);
          background: var(--card-background-color); color: var(--primary-text-color); }
        ul { list-style: none; margin: 8px 0 0; padding: 0; max-height: 260px; overflow-y: auto; }
        li { padding: 10px 4px; border-bottom: 1px solid var(--divider-color); cursor: pointer; }
        li:hover, li:focus { background: var(--secondary-background-color); outline: none; }
        .sub { color: var(--secondary-text-color); font-size: 0.85em; }
        .msg { margin-top: 8px; color: var(--secondary-text-color); }
        .panel { margin-top: 12px; padding: 12px; border-radius: 8px;
          background: var(--secondary-background-color); }
        .panel h3 { margin: 0 0 8px; }
        .row { display: flex; justify-content: space-between; gap: 8px; padding: 2px 0; }
        .care { margin-top: 8px; font-size: 0.9em; color: var(--secondary-text-color); }
        .actions { margin-top: 12px; display: flex; gap: 8px; flex-wrap: wrap; }
        button { padding: 8px 14px; border-radius: 8px; border: none; cursor: pointer;
          background: var(--primary-color); color: var(--text-primary-color, #fff); font-size: 14px; }
        button.secondary { background: transparent; color: var(--primary-color);
          border: 1px solid var(--primary-color); }
        a { color: var(--primary-color); }
      </style>
      <ha-card header="${this._config.title || "Pflanzenart suchen"}">
        <div class="pending"></div>
        <input type="search" placeholder="Name der Art, Vorschläge erscheinen beim Tippen" autocomplete="off" />
        <ul></ul>
        <div class="msg"></div>
        <div class="panel" hidden></div>
      </ha-card>`;
    this._input = this._root.querySelector("input");
    this._list = this._root.querySelector("ul");
    this._msg = this._root.querySelector(".msg");
    this._panel = this._root.querySelector(".panel");
    this._pending = this._root.querySelector(".pending");
    this._input.addEventListener("input", () => this._onInput());
    this._input.addEventListener("focus", () => this._render());
    this._input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        const first = this._list.querySelector("li");
        if (first) { e.preventDefault(); first.focus(); }
      } else if (e.key === "Escape") {
        this._input.value = "";
        this._remote = [];
        this._render();
      }
    });
  }

  async _load() {
    try {
      const res = await this._hass.callWS({ type: "pflanzenpflege/suggestions" });
      this._suggestions = res.suggestions || [];
      this._used = new Set(res.used || []);
      this._showPending(res.pending);
      this._render();
    } catch (err) {
      this._msg.textContent = this._errText(err);
    }
  }

  _errText(err) {
    return err && err.message ? err.message : "Fehler.";
  }

  _showPending(pending) {
    this._pending.innerHTML = "";
    if (!pending) return;
    const box = document.createElement("div");
    box.className = "panel";
    box.append(document.createTextNode(`Vorgemerkt: ${pending.name}. `));
    const link = document.createElement("a");
    link.href = "/config/integrations/integration/pflanzenpflege";
    link.textContent = "Jetzt Pflanze hinzufügen";
    const clear = document.createElement("button");
    clear.className = "secondary";
    clear.textContent = "Vormerkung löschen";
    clear.addEventListener("click", async () => {
      try { await this._hass.callWS({ type: "pflanzenpflege/clear" }); } catch (e) { /* ignore */ }
      this._showPending(null);
    });
    const actions = document.createElement("div");
    actions.className = "actions";
    actions.append(clear);
    box.append(link, actions);
    this._pending.append(box);
  }

  _onInput() {
    clearTimeout(this._timer);
    const query = this._input.value.trim();
    this._render();
    if (query.length < 3) {
      this._remote = [];
      return;
    }
    this._msg.textContent = "Suche...";
    this._timer = setTimeout(() => this._search(query), 350);
  }

  async _search(query) {
    const token = (this._token = (this._token || 0) + 1);
    try {
      const results = await this._hass.callWS({ type: "pflanzenpflege/search", query });
      if (token !== this._token) return;
      this._remote = results;
      this._msg.textContent = "";
      this._render();
      if (!this._list.children.length) this._msg.textContent = "Keine Treffer.";
    } catch (err) {
      if (token !== this._token) return;
      this._msg.textContent = this._errText(err);
    }
  }

  _items() {
    const q = this._input.value.trim().toLowerCase();
    const local = this._suggestions
      .filter((s) => !q || s.name.toLowerCase().includes(q))
      .slice(0, MAX_LOCAL);
    const seen = new Set(local.map((s) => s.pid));
    const remote = this._remote.filter((r) => !seen.has(r.pid));
    return [...local, ...remote];
  }

  _render() {
    this._list.innerHTML = "";
    for (const item of this._items()) {
      const li = document.createElement("li");
      li.tabIndex = 0;
      li.textContent = item.name;
      const notes = [];
      if (item.category) notes.push(item.category);
      if (this._used.has(item.pid)) notes.push("bereits bei einer Pflanze genutzt");
      if (notes.length) {
        const sub = document.createElement("div");
        sub.className = "sub";
        sub.textContent = notes.join(" · ");
        li.appendChild(sub);
      }
      li.addEventListener("click", () => this._preview(item));
      li.addEventListener("keydown", (e) => {
        if (e.key === "Enter") this._preview(item);
        else if (e.key === "ArrowDown" && li.nextElementSibling) { e.preventDefault(); li.nextElementSibling.focus(); }
        else if (e.key === "ArrowUp") {
          e.preventDefault();
          (li.previousElementSibling || this._input).focus();
        }
      });
      this._list.appendChild(li);
    }
  }

  async _preview(item) {
    this._panel.hidden = false;
    this._panel.textContent = "Lade Artdaten...";
    try {
      const d = await this._hass.callWS({ type: "pflanzenpflege/detail", pid: item.pid });
      this._panel.innerHTML = "";
      const h = document.createElement("h3");
      h.textContent = d.name || item.name;
      this._panel.appendChild(h);
      const need = { dry: "trocken", moderate: "mäßig", wet: "feucht" }[d.water_need];
      const rows = [
        ["Temperatur", d.temperature_c, "°C"],
        ["Luftfeuchte", d.humidity_pct, "%"],
        ["Bodenfeuchte", d.soil_moisture_pct, "%"],
        ["Licht", d.light_lux, "lx"],
      ];
      for (const [label, range, unit] of rows) {
        if (!range) continue;
        this._row(label, `${range[0]} bis ${range[1]} ${unit}`);
      }
      if (need) this._row("Wasserbedarf (Vorschlag)", need);
      const labels = { watering: "Gießen", sunlight: "Licht", soil: "Boden", pruning: "Schnitt", fertilization: "Düngen" };
      for (const [key, text] of Object.entries(d.care || {})) {
        const p = document.createElement("div");
        p.className = "care";
        p.textContent = `${labels[key] || key}: ${text}`;
        this._panel.appendChild(p);
      }
      const actions = document.createElement("div");
      actions.className = "actions";
      const pick = document.createElement("button");
      pick.textContent = "Art vormerken";
      pick.addEventListener("click", () => this._select(item));
      const close = document.createElement("button");
      close.className = "secondary";
      close.textContent = "Schließen";
      close.addEventListener("click", () => { this._panel.hidden = true; });
      actions.append(pick, close);
      this._panel.appendChild(actions);
    } catch (err) {
      this._panel.textContent = this._errText(err);
    }
  }

  _row(label, value) {
    const row = document.createElement("div");
    row.className = "row";
    const a = document.createElement("span");
    a.textContent = label;
    const b = document.createElement("span");
    b.textContent = value;
    row.append(a, b);
    this._panel.appendChild(row);
  }

  async _select(item) {
    try {
      await this._hass.callWS({ type: "pflanzenpflege/select", pid: item.pid, name: item.name });
      this._panel.hidden = true;
      this._showPending({ pid: item.pid, name: item.name });
    } catch (err) {
      this._msg.textContent = this._errText(err);
    }
  }
}

customElements.define("pflanzenpflege-search-card", PflanzenpflegeSearchCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "pflanzenpflege-search-card",
  name: "Pflanzenpflege Artsuche",
  description: "Pflanzenart in OpenPlantbook suchen und für die nächste Pflanze vormerken.",
});
