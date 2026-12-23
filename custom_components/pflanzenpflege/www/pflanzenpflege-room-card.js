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
      hydroWater: "Wasser nachgefüllt",
      hydroFertilize: "Lösung gewechselt",
      tox_pets: "Giftig für Haustiere",
      tox_humans: "Giftig für Menschen",
      tox_both: "Giftig für Menschen und Haustiere",
      cold: (c) => `Draußen werden bis ${c} °C erwartet. Besser reinholen.`,
      moisture: "Bodenfeuchte",
      add: "Pflanze",
      addTitle: "Neue Pflanze",
      name: "Name",
      species: "Art",
      area: "Raum",
      choose: "Bitte wählen",
      placement: "Standort",
      indoor: "Drinnen",
      outdoor: "Draußen",
      waterNeed: "Wasserbedarf",
      auto: "Automatisch",
      dry: "Trocken",
      moderate: "Mäßig",
      wet: "Feucht",
      pot: "Topfdurchmesser in cm",
      light: "Licht",
      bright: "Hell",
      medium: "Mittel",
      low: "Dunkel",
      substrate: "Substrat",
      soil: "Erde",
      coco: "Kokos",
      hydro: "Hydro",
      mineral: "Mineralisch",
      other: "Anderes",
      lastWatered: "Zuletzt gegossen",
      photo: "Foto",
      more: "Mehr Angaben",
      save: "Speichern",
      saveNext: "Speichern und nächste",
      saved: (n) => `${n} gespeichert.`,
      identify: "Art erkennen (Pl@ntNet)",
      identifying: "Foto wird erkannt ...",
      identifyHint: "Vorschläge von Pl@ntNet, bitte prüfen:",
      identifyNone: "Keine Pflanze erkannt. Versuch es mit einem Blatt oder einer Blüte aus der Nähe.",
      missing: "Name und Raum fehlen noch.",
      round: "Gießrunde",
      roundOf: (i, n) => `Pflanze ${i} von ${n}`,
      done: "Erledigt",
      skip: "Überspringen",
      roundEnd: "Runde beendet",
      roundSum: (d, k) => `${d} ${d === 1 ? "Pflanze" : "Pflanzen"} versorgt, ${k} übersprungen.`,
      vacation: "Urlaub",
      from: "Abreise",
      to: "Rückkehr",
      pause: "Meine Erinnerungen in dieser Zeit pausieren",
      preview: "Vorschau",
      remove: "Löschen",
      before: "Vor der Abreise",
      during: "Während des Urlaubs",
      nothing: "Nichts fällig.",
      share: "Liste teilen",
      copied: "Liste kopiert.",
      copyHint: "Zum Kopieren markieren:",
      vacationBar: (a, b, p) => `Urlaub ${a} bis ${b}${p ? ", Erinnerungen pausiert" : ""}`,
      vacationSaved: "Urlaub gespeichert.",
      vacationHint: "Annahme: Alles wird pünktlich erledigt. Wetter und Rückmeldungen können Termine noch verschieben.",
      listTitle: "Pflanzenpflege",
      diary: "Fototagebuch",
      addPhoto: "Foto hinzufügen",
      deletePhoto: "Foto löschen",
      reallyDelete: "Wirklich löschen?",
      uploading: "Wird geladen ...",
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
      hydroWater: "Water refilled",
      hydroFertilize: "Solution replaced",
      tox_pets: "Toxic to pets",
      tox_humans: "Toxic to humans",
      tox_both: "Toxic to humans and pets",
      cold: (c) => `Down to ${c} °C expected outside. Better bring it in.`,
      moisture: "Soil moisture",
      add: "Plant",
      addTitle: "New plant",
      name: "Name",
      species: "Species",
      area: "Room",
      choose: "Please choose",
      placement: "Place",
      indoor: "Inside",
      outdoor: "Outside",
      waterNeed: "Water need",
      auto: "Automatic",
      dry: "Dry",
      moderate: "Moderate",
      wet: "Wet",
      pot: "Pot diameter in cm",
      light: "Light",
      bright: "Bright",
      medium: "Medium",
      low: "Dark",
      substrate: "Substrate",
      soil: "Soil",
      coco: "Coco",
      hydro: "Hydro",
      mineral: "Mineral",
      other: "Other",
      lastWatered: "Last watered",
      photo: "Photo",
      more: "More details",
      save: "Save",
      saveNext: "Save and next",
      saved: (n) => `${n} saved.`,
      identify: "Identify species (Pl@ntNet)",
      identifying: "Identifying ...",
      identifyHint: "Suggestions from Pl@ntNet, please check:",
      identifyNone: "No plant recognized. Try a leaf or flower up close.",
      missing: "Name and room are missing.",
      round: "Watering round",
      roundOf: (i, n) => `Plant ${i} of ${n}`,
      done: "Done",
      skip: "Skip",
      roundEnd: "Round finished",
      roundSum: (d, k) => `${d} ${d === 1 ? "plant" : "plants"} done, ${k} skipped.`,
      vacation: "Vacation",
      from: "Departure",
      to: "Return",
      pause: "Pause my reminders during this time",
      preview: "Preview",
      remove: "Delete",
      before: "Before you leave",
      during: "During the vacation",
      nothing: "Nothing due.",
      share: "Share list",
      copied: "List copied.",
      copyHint: "Select to copy:",
      vacationBar: (a, b, p) => `Vacation ${a} to ${b}${p ? ", reminders paused" : ""}`,
      vacationSaved: "Vacation saved.",
      vacationHint: "Assumes everything is done on time. Weather and feedback can still move dates.",
      listTitle: "Plant care",
      diary: "Photo diary",
      addPhoto: "Add photo",
      deletePhoto: "Delete photo",
      reallyDelete: "Really delete?",
      uploading: "Uploading ...",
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
    .tools { display: flex; flex-wrap: wrap; gap: 6px; padding: 12px 16px 4px; }
    .tools button { display: inline-flex; align-items: center; gap: 6px; }
    .tools ha-icon { --mdc-icon-size: 18px; }
    .bar { padding: 6px 16px; font-size: 0.9em; color: var(--secondary-text-color, #727272); }
    .chip.cold { color: var(--info-color, #039be5); font-weight: 500; }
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
    h2.t { margin: 0 0 8px; font-size: 1.25em; font-weight: 500; }
    select, textarea { font: inherit; width: 100%; min-height: 36px; padding: 6px 10px; border-radius: 8px;
      box-sizing: border-box; border: 1px solid var(--divider-color, #cccccc);
      background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121); }
    input[type=checkbox] { width: 20px; min-height: 20px; height: 20px; flex: none; margin: 0; }
    input[type=file] { border: 0; padding: 6px 0; }
    input, select, textarea { font-size: 16px; } /* smaller text makes iOS zoom in */
    label.check { display: flex; align-items: center; gap: 10px; min-height: 44px; margin: 0;
      color: var(--primary-text-color, #212121); font-size: 1em; cursor: pointer; }
    .two { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 10px; }
    @media (max-width: 359px) { .two { grid-template-columns: minmax(0, 1fr); } }
    .hits { border: 1px solid var(--divider-color, #cccccc); border-radius: 8px; margin-top: 4px;
      max-height: 180px; overflow-y: auto; }
    .hits:empty { display: none; }
    .hits button { display: block; width: 100%; text-align: left; border: 0; border-radius: 0; }
    .msg { min-height: 1.4em; margin-top: 10px; font-size: 0.9em; color: var(--secondary-text-color, #727272); }
    .msg.err { color: var(--error-color, #db4437); }
    .foot { gap: 6px; flex-wrap: wrap; }
    .hero { width: 100%; height: 200px; border-radius: 12px; overflow: hidden; margin: 8px 0;
      background: var(--secondary-background-color, #f2f2f2); display: flex; align-items: center;
      justify-content: center; }
    .hero img { width: 100%; height: 100%; object-fit: cover; }
    .photos { display: grid; grid-template-columns: repeat(auto-fill, minmax(84px, 1fr)); gap: 6px; margin-top: 6px; }
    .photos button { padding: 0; border-radius: 8px; overflow: hidden; border-width: 2px; font-size: 0.8em; }
    .photos button.on { border-color: var(--primary-color, #03a9f4); }
    .photos img { display: block; width: 100%; aspect-ratio: 1; object-fit: cover; }
    .view img { width: 100%; border-radius: 8px; margin-top: 6px; display: block; }
    .wide { grid-column: 1 / -1; }
    .plan { font-size: 0.95em; margin: 4px 0; }
    .plan .s { display: block; }
    .foot { display: flex; justify-content: flex-end; margin-top: 16px; }
    button { font: inherit; cursor: pointer; border: 1px solid var(--divider-color, #cccccc);
             background: var(--card-background-color, #fff); color: var(--primary-text-color, #212121);
             border-radius: 18px; padding: 6px 12px; min-height: 36px; }
    button:hover { border-color: var(--primary-color, #03a9f4); }
    button.due { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff);
                 border-color: var(--primary-color, #03a9f4); }
    button.danger { color: var(--error-color, #db4437); }
    [hidden] { display: none !important; }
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
        const message = { type: "pflanzenpflege/overview", full: true };
        if (this._config && this._config.room) message.room = this._config.room;
        const unsub = await this._hass.connection.subscribeMessage((data) => {
          this._rooms = data.rooms;
          this._vacation = data.vacation;
          this._canIdentify = data.identify;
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
            ${this._toolbar()}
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

    get _admin() {
      return Boolean(this._hass && this._hass.user && this._hass.user.is_admin);
    }

    _dueTasks(plant) {
      return ["watering", "fertilizing"].filter((k) => this._days(plant.tasks[k].due) <= 0);
    }

    _toolbar() {
      if (this._config.tools === false || !this._rooms) return "";
      const t = this._t;
      const due = this._rooms.reduce(
        (n, room) => n + room.plants.filter((p) => this._dueTasks(p).length).length,
        0
      );
      const button = (act, icon, text, cls = "") =>
        `<button class="${cls}" data-act="${act}"><ha-icon icon="${icon}"></ha-icon>${esc(text)}</button>`;
      const v = this._vacation;
      return `<div class="tools">
          ${due ? button("round", "mdi:watering-can", `${t.round} (${due})`, "due") : ""}
          ${this._admin ? button("add", "mdi:plus", t.add) : ""}
          ${button("vacation", "mdi:beach", t.vacation)}
        </div>${
          v ? `<div class="bar">${esc(t.vacationBar(this._day(v.start), this._day(v.end), v.pause))}</div>` : ""
        }`;
    }

    /* Local date of "YYYY-MM-DD"; new Date(text) would read it as UTC. */
    _day(text) {
      const [y, m, d] = text.split("-").map(Number);
      return new Date(y, m - 1, d).toLocaleDateString(this._hass.language, { day: "numeric", month: "numeric" });
    }

    _action(plant, kind) {
      const t = this._t;
      if (plant.hydro) return kind === "watering" ? t.hydroWater : t.hydroFertilize;
      return kind === "watering" ? t.water : t.fertilize;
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
        .join("") + (plant.cold === null || plant.cold === undefined
          ? ""
          : `<span class="chip cold">❄ ${esc(Math.round(plant.cold))} °C</span>`);
      const wDue = this._days(plant.tasks.watering.due) <= 0;
      const fDue = this._days(plant.tasks.fertilizing.due) <= 0;
      const recent = this._recent[plant.id];
      let bar = "";
      if (recent) {
        const kind = recent.kind;
        const data = `data-id="${esc(plant.id)}" data-kind="${kind}"`;
        bar = `<div class="recent">
          <div class="msg" role="status">${esc(
            recent.thanks ? t.thanks : `${this._action(plant, kind)} ✓`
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
            <button class="round ${wDue ? "due" : ""}" title="${esc(this._action(plant, "watering"))}" aria-label="${esc(plant.name)}: ${esc(this._action(plant, "watering"))}" data-act="care" data-id="${esc(plant.id)}" data-kind="watering"><ha-icon icon="mdi:water"></ha-icon></button>
            <button class="round ${fDue ? "due" : ""}" title="${esc(this._action(plant, "fertilizing"))}" aria-label="${esc(plant.name)}: ${esc(this._action(plant, "fertilizing"))}" data-act="care" data-id="${esc(plant.id)}" data-kind="fertilizing"><ha-icon icon="mdi:flower"></ha-icon></button>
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
      } else if (data.act === "round") {
        this._openRound();
      } else if (data.act === "add") {
        this._openAdd();
      } else if (data.act === "vacation") {
        this._openVacation();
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
        this._dirty = false;
        clearTimeout(this._searchTimer);
        document.removeEventListener("keydown", this._onKey, true);
        const row = [...this._root.querySelectorAll("[data-open]")].find(
          (el) => el.dataset.open === this._opened
        );
        this._opened = null;
        if (row) row.focus({ preventScroll: true });
      }
    }

    /* Overlay with focus trap; clicks on [data-act] go to the handler. */
    _modal(label, inner, onAct) {
      const overlay = document.createElement("div");
      const shadow = overlay.attachShadow({ mode: "open" });
      shadow.innerHTML = `<style>${DIALOG_STYLE}</style>
        <div class="overlay"><div class="box" role="dialog" aria-modal="true" aria-label="${esc(label)}" tabindex="-1">${inner}</div></div>`;
      shadow.addEventListener("click", (ev) => {
        if (ev.target.classList.contains("overlay")) {
          if (!this._dirty) this._closeDialog(); // do not lose a half filled form
          return;
        }
        const el = ev.target.closest("[data-act]");
        if (!el) return;
        if (el.dataset.act === "close") this._closeDialog();
        else onAct({ ...el.dataset }, el);
      });
      this._onKey = (ev) => {
        if (ev.key === "Escape") {
          ev.stopPropagation();
          this._closeDialog();
        } else if (ev.key === "Tab") {
          const items = [...shadow.querySelectorAll("button, input, select, textarea, summary")].filter(
            (el) => !el.disabled && el.getClientRects().length
          );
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
      this._regions = {};
      this._dirty = false;
      const box = shadow.querySelector(".box");
      box.focus({ preventScroll: true });
      return box;
    }

    _openDialog(plant) {
      const t = this._t;
      const id = esc(plant.id);
      // Inputs stay in place; only the regions around them are refreshed.
      const inner = `<div data-region="top"></div>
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
          <h3>${esc(t.diary)}</h3>
          <div data-region="photos"></div>
          <div class="row"><button data-act="photo-pick">${esc(t.addPhoto)}</button></div>
          <input id="file" type="file" accept="image/*" hidden>
          <div data-region="care"></div>
          <div class="foot"><button data-act="close">${esc(t.close)}</button></div>`;
      this._photos = null;
      this._photo = null;
      this._confirm = false;
      const box = this._modal(plant.name, inner, (data) => {
        if (data.act.startsWith("photo")) this._photoAction(plant.id, data);
        else if (["care", "feedback", "undo"].includes(data.act)) this._dialogAction(data);
        else this._handle(data);
      });
      this._opened = plant.id;
      this._field("file").addEventListener("change", (ev) => this._addPhoto(plant.id, ev.target));
      if (plant.photos) this._loadPhotos(plant.id);
      return box;
    }

    // --- photo diary ----------------------------------------------------
    async _loadPhotos(id) {
      try {
        const photos = await this._hass.connection.sendMessagePromise({ type: "pflanzenpflege/photos", plant_id: id });
        if (this._detail !== id) return;
        this._photos = photos;
        this._renderPhotos();
      } catch (err) {
        this._toast(`${this._t.error}: ${(err && err.message) || err}`);
      }
    }

    _renderPhotos() {
      if (!this._overlay || !this._detail) return;
      const t = this._t;
      const photos = this._photos || [];
      const shown = photos.find((p) => p.id === this._photo);
      const grid = photos
        .map(
          (p) => `<button class="${p === shown ? "on" : ""}" data-act="photo-show" data-image="${esc(p.id)}">
            <img src="${esc(p.url)}" alt="" loading="lazy">${esc(this._date(p.time))}</button>`
        )
        .join("");
      const view = shown
        ? `<div class="view"><img src="${esc(shown.url)}" alt="${esc(this._date(shown.time))}">${
            this._admin
              ? `<div class="row"><button class="danger" data-act="photo-delete" data-image="${esc(shown.id)}">${esc(
                  this._confirm ? t.reallyDelete : t.deletePhoto
                )}</button></div>`
              : ""
          }</div>`
        : "";
      this._region("photos", grid ? `<div class="photos">${grid}</div>${view}` : "");
    }

    async _photoAction(id, data) {
      if (data.act === "photo-pick") {
        this._field("file").click();
      } else if (data.act === "photo-show") {
        this._photo = this._photo === data.image ? null : data.image;
        this._confirm = false;
        this._renderPhotos();
      } else if (data.act === "photo-delete") {
        if (!this._confirm) {
          this._confirm = true;
          this._renderPhotos();
          return;
        }
        const photos = await this._call({ type: "pflanzenpflege/photo_delete", plant_id: id, image_id: data.image });
        this._confirm = false;
        if (photos && this._detail === id) {
          this._photos = photos;
          this._photo = null;
        }
        this._renderPhotos();
      }
    }

    async _upload(file) {
      const body = new FormData();
      body.append("file", file);
      const response = await this._hass.fetchWithAuth("/api/file_upload", { method: "POST", body });
      if (!response.ok) throw new Error(`Upload ${response.status}`);
      return (await response.json()).file_id;
    }

    async _addPhoto(id, input) {
      const file = input.files[0];
      if (!file) return;
      input.value = "";
      this._toast(this._t.uploading);
      try {
        const photos = await this._call({
          type: "pflanzenpflege/photo_add",
          plant_id: id,
          file_id: await this._upload(file),
        });
        if (photos && this._detail === id) {
          this._photos = photos;
          this._renderPhotos();
        }
      } catch (err) {
        this._toast(`${this._t.error}: ${(err && err.message) || err}`);
      }
    }

    // --- add a plant ----------------------------------------------------
    _openAdd() {
      const t = this._t;
      const options = (keys, empty) =>
        (empty === undefined ? "" : `<option value="">${esc(empty)}</option>`) +
        keys.map((k) => `<option value="${k}">${esc(t[k])}</option>`).join("");
      const wanted = String(this._config.room || "").toLowerCase();
      const areas = Object.values(this._hass.areas || {})
        .sort((a, b) => a.name.localeCompare(b.name))
        .map((a) => {
          const on = wanted && [a.area_id, a.name.toLowerCase()].includes(wanted) ? "selected" : "";
          return `<option value="${esc(a.area_id)}" ${on}>${esc(a.name)}</option>`;
        })
        .join("");
      const inner = `<h2 class="t">${esc(t.addTitle)}</h2>
        <label for="name">${esc(t.name)}</label><input id="name" maxlength="100" autocomplete="off">
        <label for="species">${esc(t.species)}</label><input id="species" maxlength="200" autocomplete="off">
        <div class="hits" data-region="hits"></div>
        <div class="two">
          <div><label for="area">${esc(t.area)}</label><select id="area"><option value="">${esc(t.choose)}</option>${areas}</select></div>
          <div><label for="placement">${esc(t.placement)}</label><select id="placement">${options(["indoor", "outdoor"])}</select></div>
        </div>
        <label for="photo">${esc(t.photo)}</label><input id="photo" type="file" accept="image/*">
        <div class="row" id="identify" hidden><button data-act="identify">${esc(t.identify)}</button></div>
        <div data-region="guesses"></div>
        <details><summary>${esc(t.more)}</summary><div class="two">
          <div><label for="water_need">${esc(t.waterNeed)}</label><select id="water_need">${options(["dry", "moderate", "wet"], t.auto)}</select></div>
          <div><label for="pot_diameter_cm">${esc(t.pot)}</label><input id="pot_diameter_cm" inputmode="decimal"></div>
          <div><label for="light">${esc(t.light)}</label><select id="light">${options(["bright", "medium", "low"], "")}</select></div>
          <div><label for="substrate">${esc(t.substrate)}</label><select id="substrate">${options(["soil", "coco", "hydro", "mineral", "other"], "")}</select></div>
          <div class="wide"><label for="last_watered">${esc(t.lastWatered)}</label><input id="last_watered" type="date" max="${this._iso(0)}"></div>
        </div></details>
        <div class="msg" role="status"></div>
        <div class="foot"><button data-act="close">${esc(t.close)}</button>
          <button data-act="save">${esc(t.save)}</button>
          <button class="due" data-act="next">${esc(t.saveNext)}</button></div>`;
      this._pid = null;
      this._modal(t.addTitle, inner, (data) => {
        if (data.act === "hit") {
          this._pid = data.pid;
          this._field("species").value = data.name;
          if (!this._field("name").value.trim()) this._field("name").value = data.name;
          this._region("hits", "");
        } else if (data.act === "identify") {
          this._identify();
        } else if (data.act === "guess") {
          this._pid = null;
          this._field("species").value = data.species;
          if (!this._field("name").value.trim()) this._field("name").value = data.name || data.species;
          this._region("guesses", "");
          this._message("");
          // Offer the matching species data; the user picks the entry.
          if (!this._noSearch) this._searchSpecies(data.species);
        } else {
          this._savePlant(data.act === "next");
        }
      });
      this._overlay.shadowRoot.addEventListener("input", () => {
        this._dirty = true;
        this._message("");
      });
      this._field("species").addEventListener("input", () => {
        this._pid = null;
        clearTimeout(this._searchTimer);
        const query = this._field("species").value.trim();
        if (query.length < 3 || this._noSearch) {
          this._region("hits", "");
          return;
        }
        this._searchTimer = setTimeout(() => this._searchSpecies(query), 400);
      });
      this._field("photo").addEventListener("change", () => this._photoChanged());
      this._field("name").focus();
    }

    _photoChanged() {
      this._region("guesses", "");
      this._field("identify").hidden = !(this._canIdentify && this._field("photo").files.length);
    }

    async _identify() {
      const t = this._t;
      const input = this._field("photo");
      const file = input.files[0];
      if (!file || this._identifying) return;
      this._identifying = true;
      this._region("guesses", "");
      this._message(t.identifying);
      const current = () => this._field("photo") === input && input.files[0] === file;
      try {
        const found = await this._hass.connection.sendMessagePromise({
          type: "pflanzenpflege/identify",
          file_id: await this._upload(file),
        });
        if (!current()) return;
        this._message(found.length ? "" : t.identifyNone);
        if (!found.length) return;
        const rows = found
          .map(
            (f) => `<button data-act="guess" data-species="${esc(f.species)}" data-name="${esc(f.common_name || "")}">
              ${esc(f.common_name ? `${f.common_name} (${f.species})` : f.species)}, ${Math.round(f.score * 100)} %</button>`
          )
          .join("");
        this._region("guesses", `<div class="s">${esc(t.identifyHint)}</div><div class="hits">${rows}</div>`);
      } catch (err) {
        if (current()) this._message(`${t.error}: ${(err && err.message) || err}`, true);
      } finally {
        this._identifying = false;
      }
    }

    async _searchSpecies(query) {
      let found = [];
      try {
        found = await this._hass.connection.sendMessagePromise({ type: "pflanzenpflege/search", query });
      } catch (err) {
        // Without OpenPlantbook the species is just a text field.
        if (err && err.code === "not_configured") this._noSearch = true;
      }
      const field = this._field("species");
      if (!field || field.value.trim() !== query || this._pid) return;
      this._region(
        "hits",
        found
          .map((f) => `<button data-act="hit" data-pid="${esc(f.pid)}" data-name="${esc(f.name)}">${esc(f.name)}</button>`)
          .join("")
      );
    }

    _message(text, error = false) {
      const el = this._overlay && this._overlay.shadowRoot.querySelector(".msg");
      if (!el) return;
      el.textContent = text;
      el.classList.toggle("err", error);
    }

    async _savePlant(next) {
      if (this._saving) return;
      const t = this._t;
      const message = { type: "pflanzenpflege/plant_add" };
      for (const key of ["name", "species", "area", "placement", "water_need", "light", "substrate", "last_watered"]) {
        const value = this._field(key).value.trim();
        if (value) message[key] = value;
      }
      const pot = parseFloat(this._field("pot_diameter_cm").value.replace(",", "."));
      if (pot) message.pot_diameter_cm = pot;
      if (this._pid) message.pid = this._pid;
      if (!message.name || !message.area) {
        this._message(t.missing, true);
        return;
      }
      this._saving = true;
      const overlay = this._overlay;
      try {
        const file = this._field("photo").files[0];
        if (file) {
          this._message(t.uploading);
          message.file_id = await this._upload(file);
        }
        await this._hass.connection.sendMessagePromise(message);
        if (this._overlay !== overlay) return;
        if (!next) {
          this._closeDialog();
          this._toast(t.saved(message.name));
          return;
        }
        // Room, place and the other details usually stay the same for the next plant.
        for (const key of ["name", "species", "photo", "pot_diameter_cm"]) this._field(key).value = "";
        this._field("water_need").value = "";
        this._photoChanged();
        this._pid = null;
        this._dirty = false;
        this._region("hits", "");
        this._message(t.saved(message.name));
        this._field("name").focus();
      } catch (err) {
        this._message(`${t.error}: ${(err && err.message) || err}`, true);
      } finally {
        this._saving = false;
      }
    }

    // --- watering round -------------------------------------------------
    _openRound() {
      const queue = [];
      for (const room of this._rooms) {
        for (const plant of room.plants) {
          const kinds = this._dueTasks(plant);
          if (kinds.length) queue.push({ room: room.name, plant, kinds });
        }
      }
      if (!queue.length) return;
      this._round = { queue, index: 0, done: 0, skipped: 0 };
      this._modal(this._t.round, `<div data-region="round"></div>`, (data) => this._roundAction(data));
      this._renderRound();
    }

    _renderRound() {
      const t = this._t;
      const { queue, index, done, skipped } = this._round;
      if (index >= queue.length) {
        this._region(
          "round",
          `<h2 class="t">${esc(t.roundEnd)}</h2><div>${esc(t.roundSum(done, skipped))}</div>
           <div class="foot"><button class="due" data-act="close">${esc(t.close)}</button></div>`
        );
      } else {
        const { room, plant, kinds } = queue[index];
        this._region(
          "round",
          `<div class="s">${esc(t.roundOf(index + 1, queue.length))} · ${esc(room)}</div>
           ${plant.picture ? this._thumb(plant, "hero") : ""}
           <h2 class="t">${esc(plant.name)}</h2>
           ${kinds
             .map(
               (k) => `<label class="check"><input type="checkbox" checked data-kind="${k}">
                 ${esc(this._label(plant.tasks[k], k))}: ${esc(this._taskText(plant.tasks[k]))}</label>`
             )
             .join("")}
           <div class="foot"><button data-act="close">${esc(t.close)}</button>
             <button data-act="skip">${esc(t.skip)}</button>
             <button class="due" data-act="done">${esc(t.done)}</button></div>`
        );
      }
      this._overlay.shadowRoot.querySelector("button.due").focus({ preventScroll: true });
    }

    async _roundAction(data) {
      const round = this._round;
      const step = round.queue[round.index];
      if (!step || this._busy) return;
      if (data.act === "done") {
        const boxes = [...this._overlay.shadowRoot.querySelectorAll("[data-kind]")].filter((b) => b.checked);
        for (const box of boxes) {
          const res = await this._call({
            type: "pflanzenpflege/care",
            plant_id: step.plant.id,
            action: ACTION_FOR_KIND[box.dataset.kind],
          });
          if (!res) return; // stay on this plant
          box.checked = false; // a retry must not log it twice
        }
        if (boxes.length) round.done += 1;
        else round.skipped += 1;
      } else {
        round.skipped += 1;
      }
      round.index += 1;
      if (this._overlay && this._round === round) this._renderRound();
    }

    // --- vacation -------------------------------------------------------
    _iso(days) {
      const d = new Date();
      d.setDate(d.getDate() + days);
      const pad = (n) => String(n).padStart(2, "0");
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    }

    _openVacation() {
      const t = this._t;
      const v = this._vacation;
      const inner = `<h2 class="t">${esc(t.vacation)}</h2>
        <div class="two">
          <div><label for="start">${esc(t.from)}</label><input id="start" type="date" value="${v ? v.start : this._iso(1)}"></div>
          <div><label for="end">${esc(t.to)}</label><input id="end" type="date" min="${this._iso(0)}" value="${v ? v.end : this._iso(14)}"></div>
        </div>
        <label class="check"><input id="pause" type="checkbox" ${v && v.pause ? "checked" : ""}>${esc(t.pause)}</label>
        <div class="msg" role="status"></div>
        <div data-region="plan"></div>
        <div class="foot"><button data-act="close">${esc(t.close)}</button>
          ${v ? `<button class="danger" data-act="remove">${esc(t.remove)}</button>` : ""}
          <button data-act="share">${esc(t.share)}</button>
          <button class="due" data-act="save">${esc(t.save)}</button></div>`;
      this._modal(t.vacation, inner, (data) => this._vacationAction(data));
      for (const id of ["start", "end"]) this._field(id).addEventListener("change", () => this._loadPlan());
      this._loadPlan();
    }

    async _loadPlan() {
      const start = this._field("start").value;
      const end = this._field("end").value;
      this._plan = null;
      this._region("plan", "");
      if (!start || !end) return;
      try {
        const plan = await this._hass.connection.sendMessagePromise({ type: "pflanzenpflege/vacation_plan", start, end });
        if (!this._field("start") || this._field("start").value !== start || this._field("end").value !== end) return;
        this._plan = plan;
        this._message("");
      } catch (err) {
        this._message((err && err.message) || String(err), true);
        return;
      }
      const t = this._t;
      const part = (title, rows) => {
        let room = null;
        const body = rows
          .map((row) => {
            const head = row.room !== room ? `<div class="s">${esc(row.room)}</div>` : "";
            room = row.room;
            return `${head}<div class="plan"><b>${esc(row.name)}</b>${row.tasks
              .map((task) => `<span class="s">${esc(this._taskLine(task))}</span>`)
              .join("")}</div>`;
          })
          .join("");
        return `<h3>${esc(title)}</h3>${body || `<div class="s">${esc(t.nothing)}</div>`}`;
      };
      this._region(
        "plan",
        `${part(t.before, this._plan.before)}${part(t.during, this._plan.during)}<p class="s">${esc(t.vacationHint)}</p>`
      );
    }

    _taskLine(task) {
      return `${task.text}: ${task.dates.map((d) => this._day(d)).join(", ")}`;
    }

    async _vacationAction(data) {
      const t = this._t;
      if (data.act === "share") {
        if (this._plan) await this._share();
        return;
      }
      const message = { type: "pflanzenpflege/vacation_set" };
      if (data.act === "save") {
        if (!this._plan) return;
        message.start = this._field("start").value;
        message.end = this._field("end").value;
        message.pause = this._field("pause").checked;
      }
      if (await this._call(message)) {
        this._closeDialog();
        if (data.act === "save") this._toast(t.vacationSaved);
      }
    }

    async _share() {
      const t = this._t;
      const period = `${this._day(this._field("start").value)} - ${this._day(this._field("end").value)}`;
      const lines = [`${t.listTitle} ${period}`];
      let room = null;
      for (const row of this._plan.during) {
        if (row.room !== room) lines.push("", row.room);
        room = row.room;
        for (const task of row.tasks) lines.push(`- ${row.name}, ${this._taskLine(task)}`);
      }
      if (!this._plan.during.length) lines.push(t.nothing);
      const text = lines.join("\n");
      if (navigator.share) {
        try {
          await navigator.share({ text });
          return;
        } catch (err) {
          if (err && err.name === "AbortError") return;
        }
      }
      try {
        await navigator.clipboard.writeText(text);
        this._message(t.copied);
      } catch (err) {
        // No clipboard without https: show the text instead.
        this._region("plan", `<p class="s">${esc(t.copyHint)}</p><textarea rows="12" readonly>${esc(text)}</textarea>`);
        this._overlay.shadowRoot.querySelector("textarea").select();
      }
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
      if (!this._overlay) this._openDialog(plant);
      const hints = [
        plant.cold === null || plant.cold === undefined ? null : t.cold(Math.round(plant.cold)),
        t[`tox_${plant.toxicity}`],
        ...Object.values(plant.hints || {}).map((h) => t[`hint_${h}`]),
      ]
        .filter(Boolean)
        .map((text) => `<div class="hint">${esc(text)}</div>`)
        .join("");
      this._region(
        "top",
        `<div class="top">${this._thumb(plant, "big")}
          <div class="t"><h2>${esc(plant.name)}</h2><div class="sp">${esc(plant.species || "")}</div>${
            plant.moisture === null || plant.moisture === undefined
              ? ""
              : `<div class="sp">${esc(t.moisture)}: ${esc(Math.round(plant.moisture))} %</div>`
          }</div>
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
              <div class="${plant.hydro ? "grid2" : "grid3"}">
                <button class="${due} ${plant.hydro ? "wide" : ""}" data-act="care" ${data}>${esc(this._action(plant, kind))}</button>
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
