/* Pflanzenpflege room card: plants of a room with quick care buttons and a detail dialog. */
(() => {
  const TEXT = {
    de: {
      title: "Pflanzen",
      none: "Keine Pflanzen gefunden.",
      loading: "Lade ...",
      today: "heute",
      tomorrow: "morgen",
      inDays: (n) => `in ${n} Tagen`,
      overdue: (n) => `seit ${n} ${n === 1 ? "Tag" : "Tagen"} überfällig`,
      seasonBreak: (m) => `Winterpause bis ${m}`,
      last: "Zuletzt",
      never: "noch kein Eintrag",
      next: "Nächster Termin",
      care: "Pflegetipps zur Art",
      hint_too_cold: "Es ist zu kühl für diese Art.",
      hint_too_warm: "Es ist zu warm für diese Art.",
      hint_too_dry: "Die Luft ist zu trocken für diese Art.",
      hint_too_humid: "Die Luft ist zu feucht für diese Art.",
      hint_too_dark: "Der Standort ist zu dunkel für diese Art.",
      hint_too_bright: "Der Standort ist zu hell für diese Art.",
      care_watering: "Gießen",
      care_sunlight: "Licht",
      care_soil: "Boden",
      care_pruning: "Schnitt",
      care_fertilization: "Düngen",
      water: "Gegossen",
      fertilize: "Gedüngt",
      repot: "Umgetopft",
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
      diameter: "Neuer Topfdurchmesser in cm (optional)",
      noEntries: "Keine Einträge.",
      error: "Fehlgeschlagen",
      pest_found: "Schädlinge gefunden",
      illness_found: "Krankheit gefunden",
      pest_treated: "Behandelt",
    },
    en: {
      title: "Plants",
      none: "No plants found.",
      loading: "Loading ...",
      today: "today",
      tomorrow: "tomorrow",
      inDays: (n) => `in ${n} days`,
      overdue: (n) => `overdue for ${n} ${n === 1 ? "day" : "days"}`,
      seasonBreak: (m) => `winter break until ${m}`,
      last: "Last",
      never: "no entry yet",
      next: "Next",
      care: "Care tips for the species",
      hint_too_cold: "It is too cold for this species.",
      hint_too_warm: "It is too warm for this species.",
      hint_too_dry: "The air is too dry for this species.",
      hint_too_humid: "The air is too humid for this species.",
      hint_too_dark: "The spot is too dark for this species.",
      hint_too_bright: "The spot is too bright for this species.",
      care_watering: "Watering",
      care_sunlight: "Light",
      care_soil: "Soil",
      care_pruning: "Pruning",
      care_fertilization: "Fertilizing",
      water: "Watered",
      fertilize: "Fertilized",
      repot: "Repotted",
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
      diameter: "New pot diameter in cm (optional)",
      noEntries: "No entries.",
      error: "Failed",
      pest_found: "Pests found",
      illness_found: "Illness found",
      pest_treated: "Treated",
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
    .wrap { padding: 0 0 8px; container-type: inline-size; }
    .head { padding: 12px 16px 4px; font-size: 1.1em; font-weight: 500; }
    .room { padding: 8px 16px 2px; color: var(--secondary-text-color, #727272); font-size: 0.9em;
            text-transform: uppercase; letter-spacing: .04em; }
    .empty { padding: 16px; color: var(--secondary-text-color, #727272); }
    .plant { display: flex; align-items: center; gap: 12px; padding: 8px 16px; cursor: pointer; }
    .plant:focus-visible, button:focus-visible { outline: 2px solid var(--primary-color, #03a9f4); outline-offset: -2px; }
    .plant:hover { background: var(--secondary-background-color, #f2f2f2); }
    .thumb { width: 48px; height: 48px; border-radius: 50%; flex: none; object-fit: cover;
             background: var(--secondary-background-color, #f2f2f2); display: flex; align-items: center;
             justify-content: center; color: var(--secondary-text-color, #727272); overflow: hidden; }
    .thumb img { width: 100%; height: 100%; object-fit: cover; }
    .main { flex: 1; min-width: 0; }
    .name { font-weight: 500; overflow: hidden; overflow-wrap: anywhere; display: -webkit-box;
            -webkit-line-clamp: 2; -webkit-box-orient: vertical; }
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
    .recent { padding: 2px 16px 8px 76px; font-size: 0.9em; }
    .recent .msg { color: var(--secondary-text-color, #727272); }
    .recent .btns { display: flex; gap: 6px; margin-top: 4px; }
    .recent button { flex: 1; max-width: 120px; padding: 2px 6px; min-height: 36px; font-size: 0.95em;
                     white-space: nowrap; }
    @container (max-width: 380px) { .recent { padding-left: 16px; } .recent button { max-width: none; } }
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
    .kind .l { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .kind .l b { font-weight: 500; }
    .s { color: var(--secondary-text-color, #727272); font-size: 0.9em; }
    .s.late { color: var(--error-color, #db4437); }
    .row { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; align-items: center; }
    input { font: inherit; padding: 6px 10px; border-radius: 8px; min-height: 20px;
            border: 1px solid var(--divider-color, #cccccc); background: var(--card-background-color, #fff);
            color: var(--primary-text-color, #212121); box-sizing: border-box; }
    input { width: 100%; min-height: 36px; }
    label { display: block; font-size: 0.9em; color: var(--secondary-text-color, #727272); margin-top: 6px; }
    .pot { display: flex; gap: 6px; margin-top: 4px; }
    .pot input { flex: 1; min-width: 0; }
    .pot button { flex: none; }
    .grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-top: 6px; }
    .grid2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; margin-top: 6px; }
    .grid3 button, .grid2 button { padding: 6px 4px; }
    button.link { border: 0; background: none; padding: 4px 8px; min-height: 32px; margin: -4px 0; }
    button:focus-visible, input:focus-visible, summary:focus-visible {
      outline: 2px solid var(--primary-color, #03a9f4); outline-offset: 1px; }
    .hint { margin: 8px 0; padding: 8px 10px; border-radius: 8px; font-size: 0.9em;
            background: var(--secondary-background-color, #f2f2f2);
            border-left: 3px solid var(--warning-color, #ffa600); }
    details { margin-top: 16px; font-size: 0.9em; }
    summary { cursor: pointer; padding: 4px 0; }
    details p { margin: 6px 0; color: var(--secondary-text-color, #727272); }
    ul { margin: 6px 0 0; padding-left: 18px; font-size: 0.9em; color: var(--secondary-text-color, #727272); }
    button:disabled { opacity: .5; cursor: default; }
    .box:focus { outline: none; }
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
      const html = `<style>${STYLE}</style>
        <ha-card>
          <div class="wrap">
            ${title !== "" ? `<div class="head">${esc(title || t.title)}</div>` : ""}
            ${body}
          </div>
        </ha-card>`;
      if (html !== this._html) {
        this._html = html;
        this._swap(this._root, this._root, html);
        this._bind();
      }
      if (this._detail) this._renderDialog();
    }

    /* Replace content but keep the keyboard focus on the same control. */
    _swap(root, target, html) {
      const active = root.activeElement;
      const inside = active && (target === root || target.contains(active));
      const key = inside ? JSON.stringify(active.dataset) : null;
      target.innerHTML = html;
      if (!key || key === "{}") return;
      const again = [...target.querySelectorAll("[data-act],[data-open]")].find(
        (el) => JSON.stringify(el.dataset) === key
      );
      if (again) again.focus({ preventScroll: true });
    }

    _taskText(task) {
      const days = this._days(task.due);
      if (task.season_break && days > 0) {
        return this._t.seasonBreak(
          new Date(task.due).toLocaleDateString(this._hass.language, { month: "long" })
        );
      }
      if (days > 60) {
        return new Date(task.due).toLocaleDateString(this._hass.language, {
          month: "long",
          year: "numeric",
        });
      }
      return this._dueText(days);
    }

    _plantRow(plant) {
      const t = this._t;
      const chips = KINDS.filter((k) => k !== "repotting" || this._days(plant.tasks[k].due) <= 0)
        .map((kind) => {
          const days = this._days(plant.tasks[kind].due);
          const cls = days < 0 ? "late" : days === 0 ? "due" : "";
          return `<span class="chip ${cls}">${esc(this._label(plant.tasks[kind], kind))}: ${esc(
            this._taskText(plant.tasks[kind])
          )}</span>`;
        })
        .join("");
      const wDue = this._days(plant.tasks.watering.due) <= 0;
      const fDue = this._days(plant.tasks.fertilizing.due) <= 0;
      const recent = this._recent[plant.id];
      let bar = "";
      if (recent) {
        const kind = recent.kind;
        const data = `data-id="${esc(plant.id)}" data-kind="${kind}"`;
        bar = `<div class="recent">
          <div class="msg" role="status">${esc(
            recent.thanks ? t.thanks : kind === "watering" ? `${t.watered} ✓` : `${t.fertilized} ✓`
          )}</div>
          ${
            recent.thanks
              ? ""
              : `<div class="btns">
                 <button data-act="feedback" ${data} data-dir="too_early">${esc(t.tooEarly)}</button>
                 <button data-act="feedback" ${data} data-dir="too_late">${esc(t.tooLate)}</button>
                 <button class="danger" data-act="undo" ${data}>${esc(t.undo)}</button></div>`
          }
        </div>`;
      }
      return `<div class="plant" role="button" tabindex="0" data-open="${esc(plant.id)}">
          ${this._thumb(plant, "thumb")}
          <div class="main">
            <div class="name">${esc(plant.name)}</div>
            <div class="chips">${chips}</div>
          </div>
          <div class="actions">
            <button class="round ${wDue ? "due" : ""}" title="${esc(t.water)}" aria-label="${esc(plant.name)}: ${esc(t.water)}" data-act="care" data-id="${esc(plant.id)}" data-kind="watering"><ha-icon icon="mdi:water"></ha-icon></button>
            <button class="round ${fDue ? "due" : ""}" title="${esc(t.fertilize)}" aria-label="${esc(plant.name)}: ${esc(t.fertilize)}" data-act="care" data-id="${esc(plant.id)}" data-kind="fertilizing"><ha-icon icon="mdi:flower"></ha-icon></button>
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
        const open = () => {
          this._detail = el.dataset.open;
          this._renderDialog();
        };
        el.addEventListener("click", open);
        el.addEventListener("keydown", (ev) => {
          if (ev.target !== el || (ev.key !== "Enter" && ev.key !== " ")) return;
          ev.preventDefault();
          open();
        });
      });
    }

    async _call(message) {
      if (this._busy) return null; // a double tap must not log twice
      this._busy = true;
      try {
        return await this._hass.connection.sendMessagePromise(message);
      } catch (err) {
        this._toast(`${this._t.error}: ${err && err.message ? err.message : err}`);
        return null;
      } finally {
        this._busy = false;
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
        const res = await this._call({ type: "pflanzenpflege/undo", plant_id: id, kind });
        if (!res) return;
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
        const res = await this._call({
          type: "pflanzenpflege/care",
          plant_id: id,
          action: data.action,
          note: (note && note.value.trim()) || "card",
        });
        if (res && note) note.value = "";
      } else if (data.act === "repot") {
        const field = this._field("diameter");
        const message = { type: "pflanzenpflege/care", plant_id: id, action: "repotted" };
        const value = field && parseFloat(field.value.replace(",", "."));
        if (value) message.pot_diameter_cm = value;
        const res = await this._call(message);
        if (res && field) field.value = "";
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
        this._regions = null;
        document.removeEventListener("keydown", this._onKey, true);
        const row = [...this._root.querySelectorAll("[data-open]")].find(
          (el) => el.dataset.open === this._opened
        );
        if (row) row.focus({ preventScroll: true });
      }
    }

    _openDialog(plant) {
      const t = this._t;
      const id = esc(plant.id);
      const overlay = document.createElement("div");
      const shadow = overlay.attachShadow({ mode: "open" });
      // Inputs stay in place; only the regions around them are refreshed.
      shadow.innerHTML = `<style>${DIALOG_STYLE}</style>
        <div class="overlay"><div class="box" role="dialog" aria-modal="true" aria-label="${esc(plant.name)}" tabindex="-1">
          <div data-region="top"></div>
          <div data-region="kinds"></div>
          <div class="kind">
            <div data-region="repot"></div>
            <label for="diameter">${esc(t.diameter)}</label>
            <div class="pot"><input id="diameter" inputmode="decimal">
              <button data-act="repot" data-id="${id}">${esc(t.repot)}</button></div>
          </div>
          <h3>${esc(t.health)}</h3>
          <input id="note" maxlength="200" placeholder="${esc(t.note)}" aria-label="${esc(t.note)}">
          <div class="grid2">
            <button data-act="health" data-id="${id}" data-action="pest_found">${esc(t.pestFound)}</button>
            <button data-act="health" data-id="${id}" data-action="illness_found">${esc(t.illnessFound)}</button>
            <button data-act="health" data-id="${id}" data-action="pest_treated">${esc(t.pestTreated)}</button>
            <button data-act="health" data-id="${id}" data-action="checked">${esc(t.checked)}</button>
          </div>
          <div data-region="log"></div>
          <div data-region="care"></div>
          <div class="foot"><button data-act="close">${esc(t.close)}</button></div>
        </div></div>`;
      shadow.addEventListener("click", (ev) => {
        if (ev.target.classList.contains("overlay")) {
          this._closeDialog();
          return;
        }
        const el = ev.target.closest("[data-act]");
        if (!el) return;
        const data = { ...el.dataset };
        if (["care", "feedback", "undo"].includes(data.act)) this._dialogAction(data);
        else this._handle(data);
      });
      this._onKey = (ev) => {
        if (ev.key === "Escape") {
          ev.stopPropagation();
          this._closeDialog();
        } else if (ev.key === "Tab") {
          const items = [...shadow.querySelectorAll("button, input, summary")];
          const first = items[0];
          const last = items[items.length - 1];
          const active = shadow.activeElement;
          if (ev.shiftKey && (active === first || !items.includes(active))) {
            ev.preventDefault();
            last.focus();
          } else if (!ev.shiftKey && active === last) {
            ev.preventDefault();
            first.focus();
          }
        }
      };
      document.addEventListener("keydown", this._onKey, true);
      document.body.appendChild(overlay);
      this._overlay = overlay;
      this._opened = plant.id;
      this._regions = {};
      return shadow.querySelector(".box");
    }

    _region(name, html) {
      if (this._regions[name] === html) return;
      this._regions[name] = html;
      const root = this._overlay.shadowRoot;
      this._swap(root, root.querySelector(`[data-region="${name}"]`), html);
    }

    _date(iso) {
      return new Date(iso).toLocaleDateString(this._hass.language);
    }

    _kindHead(plant, kind) {
      const t = this._t;
      const task = plant.tasks[kind];
      const days = this._days(task.due);
      const learned =
        task.learned_factor && Math.abs(task.learned_factor - 1) > 0.001
          ? ` · ${esc(t.learned)} ${esc(task.learned_factor.toLocaleString(this._hass.language))}`
          : "";
      const undo = plant.can_undo[kind]
        ? `<button class="link danger" data-act="undo" data-id="${esc(plant.id)}" data-kind="${kind}">${esc(t.undo)}</button>`
        : "";
      return `<div class="l"><b>${esc(this._label(task, kind))}</b>
          <span class="s ${days < 0 ? "late" : ""}">${esc(this._taskText(task))}</span></div>
        <div class="s">${esc(t.next)}: ${esc(this._date(task.due))}${learned}</div>
        <div class="l s"><span>${esc(t.last)}: ${esc(task.last ? this._date(task.last) : t.never)}</span>${undo}</div>`;
    }

    _renderDialog() {
      const plant = this._findPlant(this._detail);
      if (!plant) {
        this._closeDialog();
        return;
      }
      const t = this._t;
      const box = this._overlay ? null : this._openDialog(plant);
      const hints = Object.values(plant.hints || {})
        .map((h) => t[`hint_${h}`])
        .filter(Boolean)
        .map((text) => `<div class="hint">${esc(text)}</div>`)
        .join("");
      this._region(
        "top",
        `<div class="top">${this._thumb(plant, "big")}
          <div class="t"><h2>${esc(plant.name)}</h2><div class="sp">${esc(plant.species || "")}</div></div>
        </div>${hints}`
      );
      this._region(
        "kinds",
        ["watering", "fertilizing"]
          .map((kind) => {
            const data = `data-id="${esc(plant.id)}" data-kind="${kind}"`;
            const due = this._days(plant.tasks[kind].due) <= 0 ? "due" : "";
            const off = plant.tasks[kind].last ? "" : "disabled";
            return `<div class="kind">${this._kindHead(plant, kind)}
              <div class="grid3">
                <button class="${due}" data-act="care" ${data}>${esc(kind === "watering" ? t.water : t.fertilize)}</button>
                <button ${off} data-act="feedback" ${data} data-dir="too_early">${esc(t.tooEarly)}</button>
                <button ${off} data-act="feedback" ${data} data-dir="too_late">${esc(t.tooLate)}</button>
              </div></div>`;
          })
          .join("")
      );
      this._region("repot", this._kindHead(plant, "repotting"));
      this._region(
        "log",
        plant.health.length
          ? `<ul>${plant.health
              .map((e) => {
                const note = e.note && e.note !== "card" ? ` (${esc(e.note)})` : "";
                return `<li>${esc(this._date(e.time))}: ${esc(t[e.type] || e.type)}${note}</li>`;
              })
              .join("")}</ul>`
          : `<div class="kind s" style="border:0">${esc(t.noEntries)}</div>`
      );
      const care = Object.entries(plant.care || {});
      this._region(
        "care",
        care.length
          ? `<details><summary>${esc(t.care)}</summary>${care
              .map(([key, text]) => `<p><b>${esc(t[`care_${key}`] || key)}:</b> ${esc(text)}</p>`)
              .join("")}</details>`
          : ""
      );
      if (box) box.focus({ preventScroll: true });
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
