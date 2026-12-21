/* Pflanzenpflege species search card: search OpenPlantbook while typing. */
class PflanzenpflegeSearchCard extends HTMLElement {
  setConfig(config) {
    this._config = config || {};
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._root) this._build();
  }

  getCardSize() {
    return 4;
  }

  _build() {
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        input { width: 100%; box-sizing: border-box; padding: 10px; font-size: 16px;
          border-radius: 8px; border: 1px solid var(--divider-color);
          background: var(--card-background-color); color: var(--primary-text-color); }
        ul { list-style: none; margin: 8px 0 0; padding: 0; }
        li { padding: 10px 4px; border-bottom: 1px solid var(--divider-color); cursor: pointer; }
        li:hover { background: var(--secondary-background-color); }
        .cat { color: var(--secondary-text-color); font-size: 0.85em; }
        .msg { margin-top: 8px; color: var(--secondary-text-color); }
        .ok { color: var(--primary-color); }
        a { color: var(--primary-color); }
      </style>
      <ha-card header="${this._config.title || "Pflanzenart suchen"}">
        <input type="search" placeholder="Name der Art (mind. 3 Zeichen)" autocomplete="off" />
        <ul></ul>
        <div class="msg"></div>
      </ha-card>`;
    this._input = this._root.querySelector("input");
    this._list = this._root.querySelector("ul");
    this._msg = this._root.querySelector(".msg");
    this._input.addEventListener("input", () => this._onInput());
  }

  _onInput() {
    clearTimeout(this._timer);
    const query = this._input.value.trim();
    if (query.length < 3) {
      this._list.innerHTML = "";
      this._msg.textContent = "";
      return;
    }
    this._timer = setTimeout(() => this._search(query), 350);
  }

  async _search(query) {
    const token = (this._token = (this._token || 0) + 1);
    this._msg.textContent = "Suche...";
    try {
      const results = await this._hass.callWS({ type: "pflanzenpflege/search", query });
      if (token !== this._token) return; // a newer search is running
      this._list.innerHTML = "";
      this._msg.textContent = results.length ? "" : "Keine Treffer.";
      for (const r of results) {
        const li = document.createElement("li");
        li.textContent = r.name;
        if (r.category) {
          const cat = document.createElement("div");
          cat.className = "cat";
          cat.textContent = r.category;
          li.appendChild(cat);
        }
        li.addEventListener("click", () => this._select(r));
        this._list.appendChild(li);
      }
    } catch (err) {
      if (token !== this._token) return;
      this._list.innerHTML = "";
      this._msg.textContent = err && err.message ? err.message : "Suche fehlgeschlagen.";
    }
  }

  async _select(result) {
    try {
      await this._hass.callWS({
        type: "pflanzenpflege/select",
        pid: result.pid,
        name: result.name,
      });
      this._list.innerHTML = "";
      this._msg.innerHTML = "";
      const ok = document.createElement("span");
      ok.className = "ok";
      ok.textContent = `Gewählt: ${result.name}. `;
      const link = document.createElement("a");
      link.href = "/config/integrations/integration/pflanzenpflege";
      link.textContent = "Jetzt Pflanze hinzufügen";
      this._msg.append(ok, link, document.createTextNode(" (gilt 30 Minuten)."));
    } catch (err) {
      this._msg.textContent = err && err.message ? err.message : "Auswahl fehlgeschlagen.";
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
