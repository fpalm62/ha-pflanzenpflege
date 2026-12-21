/* Pflanzenpflege room card: plants of a room with quick care buttons and a detail dialog. */
(() => {
  const TEXT = {
    de: {
      title: "Pflanzen",
      none: "Keine Pflanzen gefunden.",
      loading: "Lade ...",
      today: "heute",
      tomorrow: "morgen",
      inDays: (n) => `in ${n} T`,
      overdue: (n) => `überfällig (${n} T)`,
      water: "Gegossen",
      fertilize: "Gedüngt",
      repot: "Umgetopft",
      done: "Erledigt",
      undo: "Rückgängig",
      tooEarly: "Zu früh",
      tooLate: "Zu spät",
      watered: "Gegossen",
      fertilized: "Gedüngt",
      thanks: "Danke, wird gelernt.",
      close: "Schließen",
      kindWatering: "Gießen",
      kindFertilizing: "Düngen",
      kindRepotting: "Umtopfen",
      learned: "Gelernter Faktor",
      health: "Gesundheit",
      pestFound: "Schädlinge",
      illnessFound: "Krankheit",
      pestTreated: "Behandelt",
      checked: "Kontrolliert",
      note: "Notiz (optional)",
      diameter: "Neuer Topf (cm, optional)",
      noEntries: "Keine Einträge.",
      error: "Fehlgeschlagen",
      pest_found: "Schädlinge gefunden",
      illness_found: "Krankheit gefunden",
      pest_treated: "Behandelt",
      checked_log: "Kontrolliert",
    },
    en: {
      title: "Plants",
      none: "No plants found.",
      loading: "Loading ...",
      today: "today",
      tomorrow: "tomorrow",
      inDays: (n) => `in ${n} d`,
      overdue: (n) => `overdue (${n} d)`,
      water: "Watered",
      fertilize: "Fertilized",
      repot: "Repotted",
      done: "Done",
      undo: "Undo",
      tooEarly: "Too early",
      tooLate: "Too late",
      watered: "Watered",
      fertilized: "Fertilized",
      thanks: "Thanks, learning from it.",
      close: "Close",
      kindWatering: "Watering",
      kindFertilizing: "Fertilizing",
      kindRepotting: "Repotting",
      learned: "Learned factor",
      health: "Health",
      pestFound: "Pests",
      illnessFound: "Illness",
      pestTreated: "Treated",
      checked: "Checked",
      note: "Note (optional)",
      diameter: "New pot (cm, optional)",
      noEntries: "No entries.",
      error: "Failed",
      pest_found: "Pests found",
      illness_found: "Illness found",
      pest_treated: "Treated",
      checked_log: "Checked",
    },
  };
  const KINDS = ["watering", "fertilizing", "repotting"];
  const ACTION_FOR_KIND = { watering: "watered", fertilizing: "fertilized", repotting: "repotted" };
  const KIND_LABEL = {
    watering: "kindWatering",
    fertilizing: "kindFertilizing",
    repotting: "kindRepotting",
  };
  const RECENT_MS = 20000;

  const esc = (value) =>
    String(value ?? "").replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]
    );

  const STYLE = `
    .wrap { padding: 0 0 8px; }
    .head { padding: 12px 16px 4px; font-size: 1.1em; font-weight: 500; }
    .room { padding: 8px 16px 2px; color: var(--secondary-text-color, #727272); font-size: 0.9em;
            text-transform: uppercase; letter-spacing: .04em; }
    .empty { padding: 16px; color: var(--secondary-text-color, #727272); }
    .plant { display: flex; align-items: center; gap: 12px; padding: 8px 16px; cursor: pointer; }
    .plant:hover { background: var(--secondary-background-color, #f2f2f2); }
    .thumb { width: 48px; height: 48px; border-radius: 50%; flex: none; object-fit: cover;
             background: var(--secondary-background-color, #f2f2f2); display: flex; align-items: center;
             justify-content: center; color: var(--secondary-text-color, #727272); overflow: hidden; }
    .thumb img { width: 100%; height: 100%; object-fit: cover; }
    .main { flex: 1; min-width: 0; }
    .name { font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .chips { display: flex; flex-wrap: wrap; gap: 4px 10px; font-size: 0.85em;
             color: var(--secondary-text-color, #727272); }
    .chip.due { color: var(--primary-color, #03a9f4); font-weight: 500; }
    .chip.late { color: var(--error-color, #db4437); font-weight: 500; }
    .actions { display: flex; gap: 6px; flex: none; }
    button { font: inherit; cursor: pointer; border: 1px solid var(--divider-color, #cccccc);
             background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
             border-radius: 18px; padding: 6px 12px; min-height: 36px; }
    button:hover { border-color: var(--primary-color, #03a9f4); }
    button.round { width: 40px; height: 40px; min-height: 40px; padding: 0; border-radius: 50%; }
    button.due { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff);
                 border-color: var(--primary-color, #03a9f4); }
    button.danger { color: var(--error-color, #db4437); }
    button:disabled { opacity: .5; cursor: default; }
    .recent { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; padding: 2px 16px 8px 76px;
              font-size: 0.9em; }
    .recent .msg { color: var(--secondary-text-color, #727272); margin-right: 4px; }
    .recent button { padding: 2px 10px; min-height: 28px; font-size: 0.9em; }
  `;

  const DIALOG_STYLE = `
    .overlay { position: fixed; inset: 0; z-index: 9; background: rgba(0,0,0,.5); display: flex;
               align-items: center; justify-content: center; padding: 16px; box-sizing: border-box; }
    .box { background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
           border-radius: var(--ha-card-border-radius, 12px); width: 100%; max-width: 480px;
           max-height: 100%; overflow-y: auto; padding: 16px; box-sizing: border-box;
           font-family: var(--paper-font-body1_-_font-family, inherit); }
    .top { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
    .top .t { flex: 1; min-width: 0; }
    .top h2 { margin: 0; font-size: 1.25em; font-weight: 500; }
    .top .sp { color: var(--secondary-text-color, #727272); font-size: 0.9em; }
    .big { width: 64px; height: 64px; border-radius: 50%; overflow: hidden; flex: none;
           background: var(--secondary-background-color, #f2f2f2); display: flex; align-items: center;
           justify-content: center; color: var(--secondary-text-color, #727272); }
    .big img { width: 100%; height: 100%; object-fit: cover; }
    h3 { font-size: 0.85em; text-transform: uppercase; letter-spacing: .04em; font-weight: 500;
         color: var(--secondary-text-color, #727272); margin: 16px 0 6px; }
    .kind { padding: 6px 0; border-top: 1px solid var(--divider-color, #cccccc); }
    .kind:first-of-type { border-top: 0; }
    .kind .l { display: flex; justify-content: space-between; gap: 8px; }
    .kind .l b { font-weight: 500; }
    .kind .s { color: var(--secondary-text-color, #727272); font-size: 0.9em; }
    .kind .s.late { color: var(--error-color, #db4437); }
    .row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; align-items: center; }
    input { font: inherit; padding: 6px 10px; border-radius: 8px; min-height: 20px;
            border: 1px solid var(--divider-color, #cccccc); background: var(--card-background-color, #fff);
            color: var(--primary-text-color, #212121); box-sizing: border-box; }
    input.grow { flex: 1; min-width: 120px; }
    input.num { width: 130px; }
    ul { margin: 6px 0 0; padding-left: 18px; font-size: 0.9em; color: var(--secondary-text-color, #727272); }
    .foot { display: flex; justify-content: flex-end; margin-top: 16px; }
    button { font: inherit; cursor: pointer; border: 1px solid var(--divider-color, #cccccc);
             background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
             border-radius: 18px; padding: 6px 12px; min-height: 36px; }
    button:hover { border-color: var(--primary-color, #03a9f4); }
    button.due { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff);
                 border-color: var(--primary-color, #03a9f4); }
    button.danger { color: var(--error-color, #db4437); }
  `;

  class PflanzenpflegeRoomCard extends HTMLElement {
    constructor() {
      super();
      this._rooms = null;
      this._recent = {};
      this._detail = null;
      this._unsub = null;
      this._timer = null;
      this._busy = false;
      this._overlay = null;
    }

    setConfig(config) {
      this._config = config || {};
      if (!this._root) {
        this._root = this.attachShadow({ mode: "open" });
      }
      this._rooms = null;
      this._unsubscribe();
      this._subscribe();
      this._render();
    }

    set hass(hass) {
      const first = !this._hass;
      this._hass = hass;
      if (first) {
        this._subscribe();
      }
    }

    get _t() {
      const lang = (this._hass && this._hass.language) || "de";
      return TEXT[lang.startsWith("de") ? "de" : "en"];
    }

    connectedCallback() {
      this._subscribe();
    }

    disconnectedCallback() {
      this._unsubscribe();
      this._closeDialog();
      clearInterval(this._timer);
      this._timer = null;
    }

    getCardSize() {
      const count = (this._rooms || []).reduce((n, r) => n + r.plants.length + 1, 0);
      return Math.max(2, count);
    }

    getGridOptions() {
      return { columns: 12, min_columns: 6 };
    }

    static getStubConfig() {
      return {};
    }

    async _subscribe() {
      if (this._unsub || this._subscribing || !this._hass || !this.isConnected) return;
      this._subscribing = true;
      try {
        const message = { type: "pflanzenpflege/overview" };
        if (this._config && this._config.room) message.room = this._config.room;
        const unsub = await this._hass.connection.subscribeMessage((rooms) => {
          this._rooms = rooms;
          this._render();
        }, message);
        if (this._unsub === null && this.isConnected) {
          this._unsub = unsub;
        } else {
          unsub();
        }
      } catch (err) {
        this._error = String(err && err.message ? err.message : err);
        this._render();
      } finally {
        this._subscribing = false;
      }
      if (!this._timer) {
        // Refresh relative dates (days left) and expire the inline undo bars.
        this._timer = setInterval(() => {
          const now = Date.now();
          let changed = false;
          for (const id of Object.keys(this._recent)) {
            if (this._recent[id].until < now) {
              delete this._recent[id];
              changed = true;
            }
          }
          if (changed) this._render();
        }, 1000);
      }
    }

    _unsubscribe() {
      if (this._unsub) {
        try {
          this._unsub();
        } catch (err) {
          /* connection already closed */
        }
      }
      this._unsub = null;
    }

    _days(iso) {
      const due = new Date(iso);
      const a = new Date(due.getFullYear(), due.getMonth(), due.getDate());
      const now = new Date();
      const b = new Date(now.getFullYear(), now.getMonth(), now.getDate());
      return Math.round((a - b) / 86400000);
    }

    _dueText(days) {
      const t = this._t;
      if (days < 0) return t.overdue(-days);
      if (days === 0) return t.today;
      if (days === 1) return t.tomorrow;
      return t.inDays(days);
    }

    _label(task, kind) {
      const text = task.text || this._t[KIND_LABEL[kind]];
      return text.charAt(0).toUpperCase() + text.slice(1);
    }

    _thumb(plant, cls) {
      return plant.picture
        ? `<div class="${cls}"><img src="${esc(plant.picture)}" alt=""></div>`
        : `<div class="${cls}"><ha-icon icon="mdi:leaf"></ha-icon></div>`;
    }

    _render() {
      if (!this._root) return;
      const t = this._t;
      const title = this._config.title;
      let body;
      if (this._error) {
        body = `<div class="empty">${esc(this._error)}</div>`;
      } else if (this._rooms === null) {
        body = `<div class="empty">${esc(t.loading)}</div>`;
      } else if (!this._rooms.length) {
        body = `<div class="empty">${esc(t.none)}</div>`;
      } else {
        body = this._rooms
          .map((room) => {
            const header = !this._config.room || this._rooms.length > 1
              ? `<div class="room">${esc(room.name)}</div>`
              : "";
            return header + room.plants.map((p) => this._plantRow(p)).join("");
          })
          .join("");
      }
      this._root.innerHTML = `<style>${STYLE}</style>
        <ha-card>
          <div class="wrap">
            ${title !== "" ? `<div class="head">${esc(title || t.title)}</div>` : ""}
            ${body}
          </div>
        </ha-card>`;
      this._bind();
      if (this._detail) this._renderDialog();
    }

    _plantRow(plant) {
      const t = this._t;
      const chips = KINDS.filter((k) => k !== "repotting" || this._days(plant.tasks[k].due) <= 0)
        .map((kind) => {
          const days = this._days(plant.tasks[kind].due);
          const cls = days < 0 ? "late" : days === 0 ? "due" : "";
          return `<span class="chip ${cls}">${esc(this._label(plant.tasks[kind], kind))}: ${esc(
            this._dueText(days)
          )}</span>`;
        })
        .join("");
      const wDue = this._days(plant.tasks.watering.due) <= 0;
      const fDue = this._days(plant.tasks.fertilizing.due) <= 0;
      const recent = this._recent[plant.id];
      let bar = "";
      if (recent) {
        const kind = recent.kind;
        bar = `<div class="recent" data-bar="${esc(plant.id)}">
          <span class="msg">${esc(recent.thanks ? t.thanks : kind === "watering" ? t.watered : t.fertilized)} ✓</span>
          ${
            recent.thanks
              ? ""
              : `<button data-act="feedback" data-id="${esc(plant.id)}" data-kind="${kind}" data-dir="too_early">${esc(t.tooEarly)}</button>
                 <button data-act="feedback" data-id="${esc(plant.id)}" data-kind="${kind}" data-dir="too_late">${esc(t.tooLate)}</button>
                 <button data-act="undo" data-id="${esc(plant.id)}" data-kind="${kind}">${esc(t.undo)}</button>`
          }
        </div>`;
      }
      return `<div class="plant" data-open="${esc(plant.id)}">
          ${this._thumb(plant, "thumb")}
          <div class="main">
            <div class="name">${esc(plant.name)}</div>
            <div class="chips">${chips}</div>
          </div>
          <div class="actions">
            <button class="round ${wDue ? "due" : ""}" title="${esc(t.water)}" data-act="care" data-id="${esc(plant.id)}" data-kind="watering"><ha-icon icon="mdi:water"></ha-icon></button>
            <button class="round ${fDue ? "due" : ""}" title="${esc(t.fertilize)}" data-act="care" data-id="${esc(plant.id)}" data-kind="fertilizing"><ha-icon icon="mdi:flower"></ha-icon></button>
          </div>
        </div>${bar}`;
    }

    _bind() {
      this._root.querySelectorAll("[data-act]").forEach((el) => {
        el.addEventListener("click", (ev) => {
          ev.stopPropagation();
          this._handle(el.dataset);
        });
      });
      this._root.querySelectorAll("[data-open]").forEach((el) => {
        el.addEventListener("click", () => {
          this._detail = el.dataset.open;
          this._renderDialog();
        });
      });
    }

    async _call(message) {
      try {
        return await this._hass.connection.sendMessagePromise(message);
      } catch (err) {
        this._toast(`${this._t.error}: ${err && err.message ? err.message : err}`);
        return null;
      }
    }

    _toast(text) {
      this.dispatchEvent(
        new CustomEvent("hass-notification", {
          detail: { message: text },
          bubbles: true,
          composed: true,
        })
      );
    }

    async _handle(data) {
      const id = data.id;
      const kind = data.kind;
      if (data.act === "care") {
        const res = await this._call({
          type: "pflanzenpflege/care",
          plant_id: id,
          action: ACTION_FOR_KIND[kind],
        });
        if (res && kind !== "repotting") {
          this._recent[id] = { kind, until: Date.now() + RECENT_MS };
          this._render();
        }
      } else if (data.act === "undo") {
        await this._call({ type: "pflanzenpflege/undo", plant_id: id, kind });
        delete this._recent[id];
        this._render();
      } else if (data.act === "feedback") {
        const res = await this._call({
          type: "pflanzenpflege/feedback",
          plant_id: id,
          kind,
          direction: data.dir,
        });
        if (res) {
          this._recent[id] = { kind, thanks: true, until: Date.now() + 3000 };
          this._render();
        }
      } else if (data.act === "health") {
        const note = this._field("note");
        await this._call({
          type: "pflanzenpflege/care",
          plant_id: id,
          action: data.action,
          note: (note && note.value.trim()) || "card",
        });
        if (note) note.value = "";
      } else if (data.act === "repot") {
        const field = this._field("diameter");
        const message = { type: "pflanzenpflege/care", plant_id: id, action: "repotted" };
        const value = field && parseFloat(field.value.replace(",", "."));
        if (value) message.pot_diameter_cm = value;
        await this._call(message);
        if (field) field.value = "";
      } else if (data.act === "close") {
        this._closeDialog();
      }
    }

    _field(id) {
      return this._overlay ? this._overlay.shadowRoot.querySelector(`#${id}`) : null;
    }

    _findPlant(id) {
      for (const room of this._rooms || []) {
        const plant = room.plants.find((p) => p.id === id);
        if (plant) return plant;
      }
      return null;
    }

    _closeDialog() {
      this._detail = null;
      if (this._overlay) {
        this._overlay.remove();
        this._overlay = null;
      }
    }

    _renderDialog() {
      const plant = this._findPlant(this._detail);
      if (!plant) {
        this._closeDialog();
        return;
      }
      const t = this._t;
      const keep = {};
      if (this._overlay) {
        for (const id of ["note", "diameter"]) {
          const el = this._field(id);
          if (el) keep[id] = el.value;
        }
      } else {
        this._overlay = document.createElement("div");
        this._overlay.attachShadow({ mode: "open" });
        const overlay = this._overlay;
        overlay.addEventListener("click", (ev) => {
          if (ev.composedPath()[0] === overlay.shadowRoot.querySelector(".overlay")) {
            this._closeDialog();
          }
        });
        document.body.appendChild(this._overlay);
      }
      const kinds = KINDS.map((kind) => {
        const task = plant.tasks[kind];
        const days = this._days(task.due);
        const cls = days < 0 ? "late" : "";
        const label = kind === "watering" || kind === "fertilizing" ? this._label(task, kind) : t[KIND_LABEL[kind]];
        const learned =
          kind !== "repotting" && task.learned_factor && Math.abs(task.learned_factor - 1) > 0.001
            ? ` · ${esc(t.learned)} ${esc(task.learned_factor)}`
            : "";
        const feedback =
          kind !== "repotting"
            ? `<button data-act="feedback" data-id="${esc(plant.id)}" data-kind="${kind}" data-dir="too_early">${esc(t.tooEarly)}</button>
               <button data-act="feedback" data-id="${esc(plant.id)}" data-kind="${kind}" data-dir="too_late">${esc(t.tooLate)}</button>`
            : "";
        const doneButton =
          kind === "repotting"
            ? `<input class="num" id="diameter" inputmode="decimal" placeholder="${esc(t.diameter)}">
               <button class="${days <= 0 ? "due" : ""}" data-act="repot" data-id="${esc(plant.id)}">${esc(t.repot)}</button>`
            : `<button class="${days <= 0 ? "due" : ""}" data-act="care" data-id="${esc(plant.id)}" data-kind="${kind}">${esc(
                kind === "watering" ? t.water : t.fertilize
              )}</button>`;
        const undo = plant.can_undo[kind]
          ? `<button class="danger" data-act="undo" data-id="${esc(plant.id)}" data-kind="${kind}">${esc(t.undo)}</button>`
          : "";
        return `<div class="kind">
          <div class="l"><b>${esc(label)}</b><span class="s ${cls}">${esc(this._dueText(days))}</span></div>
          <div class="s">${esc(new Date(task.due).toLocaleDateString(this._hass.language))}${learned}</div>
          <div class="row">${doneButton}${feedback}${undo}</div>
        </div>`;
      }).join("");
      const log = plant.health.length
        ? `<ul>${plant.health
            .map((e) => {
              const name = t[e.type] || (e.type === "checked" ? t.checked_log : e.type);
              const when = new Date(e.time).toLocaleDateString(this._hass.language);
              return `<li>${esc(when)}: ${esc(name)}${e.note && e.note !== "card" ? ` (${esc(e.note)})` : ""}</li>`;
            })
            .join("")}</ul>`
        : `<div class="s" style="color:var(--secondary-text-color, #727272);font-size:.9em">${esc(t.noEntries)}</div>`;
      this._overlay.shadowRoot.innerHTML = `<style>${DIALOG_STYLE}</style>
        <div class="overlay"><div class="box">
          <div class="top">
            ${this._thumb(plant, "big")}
            <div class="t"><h2>${esc(plant.name)}</h2><div class="sp">${esc(plant.species || "")}</div></div>
          </div>
          ${kinds}
          <h3>${esc(t.health)}</h3>
          <div class="row">
            <input class="grow" id="note" placeholder="${esc(t.note)}">
          </div>
          <div class="row">
            <button data-act="health" data-id="${esc(plant.id)}" data-action="pest_found">${esc(t.pestFound)}</button>
            <button data-act="health" data-id="${esc(plant.id)}" data-action="illness_found">${esc(t.illnessFound)}</button>
            <button data-act="health" data-id="${esc(plant.id)}" data-action="pest_treated">${esc(t.pestTreated)}</button>
            <button data-act="health" data-id="${esc(plant.id)}" data-action="checked">${esc(t.checked)}</button>
          </div>
          ${log}
          <div class="foot"><button data-act="close">${esc(t.close)}</button></div>
        </div></div>`;
      const shadow = this._overlay.shadowRoot;
      for (const [id, value] of Object.entries(keep)) {
        const el = shadow.querySelector(`#${id}`);
        if (el) el.value = value;
      }
      shadow.querySelectorAll("[data-act]").forEach((el) => {
        el.addEventListener("click", () => {
          const data = { ...el.dataset };
          if (data.act === "care" || data.act === "feedback" || data.act === "undo") {
            // Dialog actions do not need the inline bar of the list.
            this._dialogAction(data);
          } else {
            this._handle(data);
          }
        });
      });
    }

    async _dialogAction(data) {
      if (data.act === "care") {
        await this._call({
          type: "pflanzenpflege/care",
          plant_id: data.id,
          action: ACTION_FOR_KIND[data.kind],
        });
      } else if (data.act === "undo") {
        await this._call({ type: "pflanzenpflege/undo", plant_id: data.id, kind: data.kind });
      } else if (data.act === "feedback") {
        const res = await this._call({
          type: "pflanzenpflege/feedback",
          plant_id: data.id,
          kind: data.kind,
          direction: data.dir,
        });
        if (res) this._toast(this._t.thanks);
      }
    }
  }

  if (!customElements.get("pflanzenpflege-room-card")) {
    customElements.define("pflanzenpflege-room-card", PflanzenpflegeRoomCard);
  }
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === "pflanzenpflege-room-card")) {
    window.customCards.push({
      type: "pflanzenpflege-room-card",
      name: "Pflanzenpflege: Raum",
      description: "Pflanzen eines Raums mit Gießen, Düngen, Rückgängig und Details.",
    });
  }
})();
