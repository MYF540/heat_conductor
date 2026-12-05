/*
 * HeatConductor sidebar panel.
 *
 * Dependency-free web component (no build step). Talks to the integration via
 * the WebSocket commands heat_conductor/* and to the recorder for history.
 * Everyone can view; only admins can change parameters or reset learning.
 */

const I18N = {
  de: {
    title: "HeatConductor",
    tabs: { overview: "Übersicht", params: "Parameter", learning: "Lernen", schedule: "Zeitplan", simulate: "Was-wäre-wenn", log: "Protokoll", export: "Export" },
    exp: {
      values: "Messwerte", range: "Zeitraum", from: "Von", to: "Bis", interval: "Raster", source: "Quelle", format: "Format",
      h24: "24 h", d7: "7 Tage", d30: "30 Tage", y1: "1 Jahr",
      m5: "5 min", m15: "15 min", h1: "1 h",
      auto: "Automatisch", states: "Rohdaten", statistics: "Stundenstatistik",
      series: "Werte", central: "Zentral", all: "alle", none: "keine", noSeries: "Keine Werte verfügbar.",
      download: "Herunterladen", downloading: "Lade herunter …",
      retention: "Rohdaten gibt es laut Recorder nur für die letzten {days} Tage; ältere Zeiträume kommen als Stundenmittel/Min/Max.",
      retentionUnknown: "Rohdaten sind nur begrenzt verfügbar; ältere Zeiträume kommen als Stundenmittel/Min/Max.",
      intervalCsvOnly: "Das Raster gilt nur für CSV.",
      more: "Weitere Daten", learning: "Lernverlauf", changelog: "Änderungsprotokoll", daily: "Tageswerte",
      dailyHint: "Tageswerte gelten für den oben gewählten Zeitraum (je Tag eine Zeile, aus der Langzeitstatistik).",
      pickSeries: "Bitte mindestens einen Wert auswählen.", badRange: "Ungültiger Zeitraum.",
      failed: "Export fehlgeschlagen",
    },
    loading: "Lade …",
    notLoaded: "HeatConductor ist nicht eingerichtet.",
    refresh: "Aktualisieren",
    boiler: "Kessel",
    state: "Zustand",
    reason: "Grund",
    requestHeat: "Kessel freigegeben",
    burner: "Brenner",
    yes: "ja", no: "nein", unknown: "unbekannt",
    observation: "Beobachtungsmodus", automation: "Automatik", roomControl: "Raumsteuerung",
    on: "an", off: "aus",
    totalDemand: "Gesamtbedarf",
    startThreshold: "Start-Schwelle", stopThreshold: "Stopp-Schwelle",
    timers: "Zeitschutz",
    confirm: "Bestätigung", minRun: "Mindest-Freigabedauer", minPause: "Pause zwischen Freigaben",
    startsHour: "Freigaben in der letzten Stunde",
    burnerStartsRelease: "Brennerstarts in dieser Freigabe",
    notHeating: "Kessel heizt trotz Freigabe nicht – Einbauregler prüfen",
    remaining: "Rest",
    outdoor: "Außen", smoothed: "geglättet", forecast: "Vorhersage 12 h",
    flow: "Vorlauf", return: "Rücklauf", spread: "Spreizung",
    energyToday: "Gas heute", power: "Leistung", modulation: "Modulation",
    rooms: "Räume",
    room: "Raum", temp: "Ist", target: "Soll", source: "Grund", valve: "Ventil", deficit: "Defizit",
    demand: "Bedarf", weight: "Gewicht", status: "Status",
    history: "Verlauf", h24: "24 h", d7: "7 Tage",
    noHistory: "Keine Verlaufsdaten.",
    readOnly: "Nur Administratoren können Parameter ändern.",
    save: "Speichern", discard: "Verwerfen", resetDefault: "Standard", resetAll: "Alle auf Standard",
    changed: "geändert", saved: "Gespeichert", default: "Standard",
    higher: "Höher",
    simulateDraft: "Entwurf simulieren",
    groups: {
      start_stop: "Start und Stopp", cycle_protection: "Takt-Schutz", heating_limit: "Heizgrenze und Frost",
      safety: "Sicherheit", sensors: "Sensorik", energy: "Energie und Gas",
      room_control: "Raumsteuerung", usage: "Nutzungserkennung", sleep: "Nacht und Schlaf", vacation: "Urlaub",
      learning: "Lernen und Vorausschau", network: "Wärmeverbund", shutters: "Rollläden",
    },
    network: "Wärmeverbund",
    networkIntro: "Jede Freigabe wird für möglichst viele Räume genutzt: Räume, die bald selbst Wärme bräuchten, heizen mit, weitere Räume öffnen, solange der Kessel zu wenig Wärme loswird, und nach der Freigabe geht die Restwärme in die Räume.",
    networkState: "Status",
    networkStates: { active: "aktiv", switch_off: "aus – nur Vorschau", room_control_off: "Vorschau – Raumsteuerung ist aus", observation_mode: "Vorschau – Beobachtungsmodus" },
    networkPhase: "Gerade",
    phases: { idle: "Ruhe", release: "Freigabe", residual: "Restwärme wird genutzt" },
    heatingSurface: "Offene Heizfläche",
    heatingSurfaceNeeded: "benötigt",
    radiatorsUnit: "Heizkörper",
    learnedTag: "gelernt", startValue: "Startwert",
    nextNeed: "Nächster Wärmebedarf",
    bundling: "Start wartet auf",
    coHeatedNow: "Mitgeheizt",
    wouldCoHeat: "Würde mitheizen",
    none: "keiner",
    coHeat: "Verbund",
    coHeatUntil: "bis",
    coHeatReasons: { soon: "bald Bedarf", preheat: "Komfort beginnt bald", sink: "Kessel-Abnahme" },
    coHeatOff: "ausgeschlossen",
    needIn: "Bedarf in",
    needNow: "jetzt",
    coHeatPreview: "Vorschau",
    overshoot: "Nachheizen",
    usedOvershoot: "Wie weit der Raum nach dem Schließen noch wärmer wird. Das Mitheizen endet um so viel früher.",
    sinkTitle: "Heizfläche und Brennerlaufzeit",
    sinkIntro: "Jeder Brennerlauf innerhalb einer Freigabe (ohne den ersten) zeigt, wie lange der Brenner bei wie viel offener Heizfläche läuft. Daraus folgt, wie viele Heizkörper offen sein müssen, damit ein Lauf die Ziel-Laufzeit erreicht.",
    sinkNeeded: "Benötigt für {minutes} min",
    sinkContinuous: "Brenner läuft durch ab",
    sinkPoints: "Brennerlaufzeit (min) über offener Heizfläche (Heizkörper)",
    kpiTitle: "Tageswerte mit und ohne Wärmeverbund",
    kpiDay: "Tag", kpiNetwork: "Verbund", kpiReleases: "Freigaben", kpiStarts: "Brennerstarts",
    kpiMeanRun: "Ø Lauf", kpiShort: "unter 3 min", kpiCoHeats: "Mitheizen", kpiGas: "Gas",
    kpiPerDegreeDay: "je Gradtag", kpiToday: "heute",
    kpiAverage: "Mittel", kpiWith: "mit Verbund", kpiWithout: "ohne Verbund",
    learningIntro: "Gelernte Werte mit Anzahl der Messungen und Streuung. Werte werden erst ab 3 Messungen verwendet.",
    heatRate: "Aufheizrate", coolingTau: "Auskühl-Zeitkonstante", deadTime: "Totzeit",
    samples: "Messungen", mean: "Mittel", std: "Streuung", band: "Außentemperatur",
    bands: { all: "gesamt", below_0: "unter 0 °C", "0_5": "0–5 °C", "5_10": "5–10 °C", above_10: "über 10 °C", unknown: "unbekannt" },
    usedFor: "Wofür",
    usedHeat: "Optimaler Start: Wann muss geheizt werden, damit es rechtzeitig warm ist?",
    usedCool: "Vorausschau: Wie schnell kühlt der Raum ohne Heizung aus?",
    usedDead: "Verzögerung zwischen Ventil auf und spürbarer Erwärmung.",
    heatPoints: "Aufheizrate gegen Außentemperatur", coolPoints: "Zeitkonstante gegen Temperaturdifferenz innen–außen",
    learnHistory: "Lernverlauf (Tageswerte)",
    boilerCycles: "Brennerzyklen", runs: "Laufzeiten", pauses: "Pausen",
    heatingCurve: "Heizkurve des Kesselreglers", slope: "Steilheit", flowAt0: "Vorlauf bei 0 °C",
    curveAdvice: "Heizkurven-Empfehlung",
    unreachable: "Räume, die ihr Soll nicht erreichen",
    unreachableHint: "In mindestens 5 der letzten 7 Tage war der Raum an mehr als 40 % der Heizzeit um 0,5 K oder mehr zu kalt bei hohem Bedarf. Es wird nichts automatisch geändert.",
    shortShare: "Anteil zu kalt", shortDeficit: "Mittleres Defizit", advice: "Empfehlung",
    curveIntro: "Ausgewertet wird nur durchgehender Brennerbetrieb. Je Außentemperatur-Bereich bestimmt der am weitesten geöffnete Raum (Engpass), wie warm der Vorlauf sein muss. Ziel: dieser Raum hält seine Solltemperatur bei etwa {valve} Ventilöffnung.",
    curveNotReady: "Noch nicht genug Daten: je Außentemperatur-Bereich mindestens {samples} Messungen (etwa 2 h durchgehender Brennerbetrieb).",
    curveSetting: "Heizkurve am Regler", curveSettingSuggested: "empfohlen etwa",
    curveShift: "Vorlauf im Mittel", curveAt0: "bei 0 °C außen",
    curveNow: "heute", curveSuggested: "empfohlen",
    curveBand: "Außen", curveBottleneck: "Engpass-Raum", curveValve: "Ventil", curveTooCold: "zu kalt",
    curveRecommended: "Vorlauf-Soll empfohlen", curveChange: "Änderung",
    curveNote: "Richtwert: am Kesselregler einstellen und danach an der gelernten Kurve prüfen, ob der Vorlauf wie empfohlen liegt. HeatConductor verstellt den Regler nicht selbst.",
    curveLegendNow: "gelernt", curveLegendSuggested: "Empfehlung",
    notEnough: "Noch nicht genug Daten.",
    resetLearning: "Lerndaten zurücksetzen", resetRoom: "Raum zurücksetzen",
    confirmReset: "Gelernte Werte wirklich löschen?",
    simIntro: "Spielt die aufgezeichneten Eingangsdaten mit den aktuellen und den Entwurfs-Parametern durch. Die Raumtemperaturen bleiben die aufgezeichneten, belastbar sind vor allem Starts und Laufzeiten.",
    draft: "Entwurf", current: "Aktuell", hours: "Zeitraum",
    run: "Simulation starten", running: "Simulation läuft …",
    noDraft: "Kein Entwurf – im Reiter Parameter Werte ändern und „Entwurf simulieren“ wählen, oder hier mit aktuellen Werten vergleichen.",
    starts: "Starts", runtime: "Laufzeit (min)", deficitShare: "Zeit mit Defizit > 0,5 K",
    realBurner: "Echter Brenner", minutes: "min",
    simChart: "Bedarf und Anforderung",
    inUse: "Nutzung", used: "genutzt", unused: "frei",
    shutter: "Rollladen", shutterQuiet: "ruhig bis",
    scheduleTitle: "Anwesenheit und vorausschauend heizen",
    scheduleIntro: "HeatConductor lernt, wann jemand zu Hause ist. Mit „Vorausschauend heizen“ wird daraus eine Vorhersage: Vor der erwarteten Ankunft wird rechtzeitig vorgeheizt, wer früher kommt, bekommt sofort Wärme, und kommt niemand, geht die Heizung nach einer Wartezeit auf Eco. Räume mit eigenem Zeitplan-Helfer folgen weiter ihrem Zeitplan.",
    daysObserved: "Beobachtete Tage",
    scheduleReady: "Vorschlag verfügbar", scheduleNotReady: "Sammelt noch Daten",
    presenceHeat: "Anwesenheit je Wochentag (dunkler = häufiger zu Hause)",
    suggestion: "Erwartete Anwesenheit",
    noWindows: "keine Komfortzeit",
    learnedScheduleState: "Vorausschauend heizen",
    nextArrival: "Nächste erwartete Ankunft",
    occupancyTexts: { present: "jemand zu Hause", expected: "Ankunft erwartet", away: "niemand erwartet" },
    learnedScheduleNow: "Anwesenheit jetzt",
    comfortNow: "Komfort", ecoNow: "Absenkung",
    weekdays: ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
    nightTitle: "Nacht und Schlaf",
    nightIntro: "Nachts gehen alle Räume auf ihre Eco-Temperatur. Ausgelöst wird das vom Nachtfenster, vom Schlafsensor oder vom gelernten Nachtfenster. Gelernt wird nur aus dem Schlafsensor.",
    nightHeat: "Schlafen je Wochentag (dunkler = häufiger im Bett)",
    nightWindows: "Gelerntes Nachtfenster",
    nightState: "Jetzt", nightWindow: "Nachtfenster", nightSource: "Auslöser", nightSince: "seit",
    nightSensor: "Schlafsensor",
    nightSources: { none: "aus", sensor: "Schlafsensor", window: "Nachtfenster", learned: "gelerntes Fenster" },
    sleeping: "Nachtabsenkung", awake: "Tagbetrieb", noWindow: "nicht gesetzt",
    inBed: "im Bett", outOfBed: "nicht im Bett",
    vacationState: "Urlaub", vacationAuto: "automatisch", vacationScheduled: "geplant",
    boilerSees: "Kessel sieht Anforderung", burnerLock: "Brennersperrzeit", boilerPump: "Heizungspumpe",
    boilerSeason: "Kessel-Betriebsart", winter: "Winter", summer: "Sommer",
    relayMismatch: "Relais und Kessel-Rückmeldung passen nicht zusammen",
    summerConflict: "Kessel steht auf Sommer, obwohl geheizt werden soll",
    flowSuspect: "Vorlauf-Rohrfühler weicht ungewöhnlich stark vom Kesselfühler ab",
    boilerFlow: "Vorlauf Kessel / Rohr", boilerSpread: "Spreizung am Kessel", typical: "üblich",
    log: "Änderungsprotokoll", time: "Zeit", user: "Benutzer", parameter: "Parameter", oldValue: "alt", newValue: "neu",
    emptyLog: "Noch keine Änderungen.",
    error: "Fehler",
  },
  en: {
    title: "HeatConductor",
    tabs: { overview: "Overview", params: "Parameters", learning: "Learning", schedule: "Schedule", simulate: "What-if", log: "Change log", export: "Export" },
    exp: {
      values: "Measurements", range: "Time range", from: "From", to: "To", interval: "Interval", source: "Source", format: "Format",
      h24: "24 h", d7: "7 days", d30: "30 days", y1: "1 year",
      m5: "5 min", m15: "15 min", h1: "1 h",
      auto: "Automatic", states: "Raw data", statistics: "Hourly statistics",
      series: "Values", central: "Central", all: "all", none: "none", noSeries: "No values available.",
      download: "Download", downloading: "Downloading …",
      retention: "According to the recorder, raw data is only available for the last {days} days; older ranges are delivered as hourly mean/min/max.",
      retentionUnknown: "Raw data is only available for a limited time; older ranges are delivered as hourly mean/min/max.",
      intervalCsvOnly: "The interval only applies to CSV.",
      more: "More data", learning: "Learning history", changelog: "Change log", daily: "Daily values",
      dailyHint: "Daily values use the time range selected above (one row per day, from long-term statistics).",
      pickSeries: "Please select at least one value.", badRange: "Invalid time range.",
      failed: "Export failed",
    },
    loading: "Loading …",
    notLoaded: "HeatConductor is not set up.",
    refresh: "Refresh",
    boiler: "Boiler", state: "State", reason: "Reason", requestHeat: "Boiler released", burner: "Burner",
    yes: "yes", no: "no", unknown: "unknown",
    observation: "Observation mode", automation: "Automation", roomControl: "Room control",
    on: "on", off: "off",
    totalDemand: "Total demand", startThreshold: "Start threshold", stopThreshold: "Stop threshold",
    timers: "Timers", confirm: "Confirmation", minRun: "Minimum release", minPause: "Pause between releases",
    startsHour: "Releases in the last hour", remaining: "left",
    burnerStartsRelease: "Burner starts in this release",
    notHeating: "Boiler does not heat despite the release – check the built-in controller",
    outdoor: "Outdoor", smoothed: "smoothed", forecast: "Forecast 12 h",
    flow: "Flow", return: "Return", spread: "Spread",
    energyToday: "Gas today", power: "Power", modulation: "Modulation",
    rooms: "Rooms", room: "Room", temp: "Actual", target: "Target", source: "Source", valve: "Valve", deficit: "Deficit",
    demand: "Demand", weight: "Weight", status: "Status",
    history: "History", h24: "24 h", d7: "7 days", noHistory: "No history.",
    readOnly: "Only administrators can change parameters.",
    save: "Save", discard: "Discard", resetDefault: "Default", resetAll: "Reset all",
    changed: "changed", saved: "Saved", default: "Default", higher: "Higher",
    simulateDraft: "Simulate draft",
    groups: {
      start_stop: "Start and stop", cycle_protection: "Cycle protection", heating_limit: "Heating limit and frost",
      safety: "Safety", sensors: "Sensors", energy: "Energy and gas",
      room_control: "Room control", usage: "Usage detection", sleep: "Night and sleep", vacation: "Vacation",
      learning: "Learning and anticipation", network: "Heat network", shutters: "Shutters",
    },
    network: "Heat network",
    networkIntro: "Every release is used for as many rooms as makes sense: rooms that would soon need heat are heated along, further rooms open while the boiler cannot get rid of enough heat, and after the release the residual heat goes into the rooms.",
    networkState: "State",
    networkStates: { active: "active", switch_off: "off – preview only", room_control_off: "preview – room control is off", observation_mode: "preview – observation mode" },
    networkPhase: "Now",
    phases: { idle: "idle", release: "release", residual: "using residual heat" },
    heatingSurface: "Open heating surface",
    heatingSurfaceNeeded: "needed",
    radiatorsUnit: "radiators",
    learnedTag: "learned", startValue: "start value",
    nextNeed: "Next heat demand",
    bundling: "Start waits for",
    coHeatedNow: "Co-heated",
    wouldCoHeat: "Would co-heat",
    none: "none",
    coHeat: "Network",
    coHeatUntil: "to",
    coHeatReasons: { soon: "demand soon", preheat: "comfort begins soon", sink: "boiler needs a sink" },
    coHeatOff: "excluded",
    needIn: "Demand in",
    needNow: "now",
    coHeatPreview: "preview",
    overshoot: "After-heating",
    usedOvershoot: "How much warmer the room still gets after its valve closed. Co-heating ends this much earlier.",
    sinkTitle: "Heating surface and burner run",
    sinkIntro: "Every burner run within a release (except the first) shows how long the burner runs with how much open heating surface. This tells how many radiators must be open for a run to reach the target run time.",
    sinkNeeded: "Needed for {minutes} min",
    sinkContinuous: "Burner runs continuously from",
    sinkPoints: "Burner run (min) over open heating surface (radiators)",
    kpiTitle: "Daily figures with and without the heat network",
    kpiDay: "Day", kpiNetwork: "Network", kpiReleases: "Releases", kpiStarts: "Burner starts",
    kpiMeanRun: "Ø run", kpiShort: "under 3 min", kpiCoHeats: "Co-heats", kpiGas: "Gas",
    kpiPerDegreeDay: "per degree day", kpiToday: "today",
    kpiAverage: "Average", kpiWith: "with network", kpiWithout: "without network",
    learningIntro: "Learned values with sample count and spread. Values are used from 3 samples on.",
    heatRate: "Heat-up rate", coolingTau: "Cooling time constant", deadTime: "Dead time",
    samples: "Samples", mean: "Mean", std: "Spread", band: "Outdoor temperature",
    bands: { all: "all", below_0: "below 0 °C", "0_5": "0–5 °C", "5_10": "5–10 °C", above_10: "above 10 °C", unknown: "unknown" },
    usedFor: "Used for",
    usedHeat: "Optimum start: when heating must begin to be warm in time.",
    usedCool: "Anticipation: how fast the room cools without heating.",
    usedDead: "Delay between valve opening and noticeable warming.",
    heatPoints: "Heat-up rate vs. outdoor temperature", coolPoints: "Time constant vs. indoor–outdoor difference",
    learnHistory: "Learning history (daily values)",
    boilerCycles: "Burner cycles", runs: "Run times", pauses: "Pauses",
    heatingCurve: "Heating curve of the boiler controller", slope: "Slope", flowAt0: "Flow at 0 °C",
    curveAdvice: "Heating curve suggestion",
    unreachable: "Rooms that do not reach their target",
    unreachableHint: "On at least 5 of the last 7 days the room was 0.5 K or more too cold for over 40 % of the heating time despite high demand. Nothing is changed automatically.",
    shortShare: "Share too cold", shortDeficit: "Mean deficit", advice: "Suggestion",
    curveIntro: "Only steady burner operation is evaluated. Per outdoor temperature range the most open room (bottleneck) decides how warm the flow has to be. Target: this room holds its setpoint at about {valve} valve opening.",
    curveNotReady: "Not enough data yet: at least {samples} samples per outdoor temperature range (about 2 h of steady burner operation).",
    curveSetting: "Curve at the controller", curveSettingSuggested: "suggested about",
    curveShift: "Flow on average", curveAt0: "at 0 °C outdoor",
    curveNow: "now", curveSuggested: "suggested",
    curveBand: "Outdoor", curveBottleneck: "Bottleneck room", curveValve: "Valve", curveTooCold: "too cold",
    curveRecommended: "Suggested flow setpoint", curveChange: "Change",
    curveNote: "Guide value: set it at the boiler controller and then check on the learned curve that the flow matches the suggestion. HeatConductor does not change the controller itself.",
    curveLegendNow: "learned", curveLegendSuggested: "suggestion",
    notEnough: "Not enough data yet.",
    resetLearning: "Reset learning", resetRoom: "Reset room", confirmReset: "Really delete learned values?",
    simIntro: "Replays recorded inputs with the current and the draft parameters. Room temperatures stay as recorded, so starts and run times are the reliable results.",
    draft: "Draft", current: "Current", hours: "Period",
    run: "Run simulation", running: "Simulation running …",
    noDraft: "No draft – change values in the Parameters tab and choose “Simulate draft”, or compare current values here.",
    starts: "Starts", runtime: "Run time (min)", deficitShare: "Time with deficit > 0.5 K",
    realBurner: "Real burner", minutes: "min", simChart: "Demand and request",
    inUse: "Usage", used: "in use", unused: "free",
    shutter: "Shutter", shutterQuiet: "quiet until",
    scheduleTitle: "Presence and predictive heating",
    scheduleIntro: "HeatConductor learns when somebody is at home. With \u201cPredictive heating\u201d this becomes a prediction: rooms are preheated in time for the expected arrival, whoever comes early gets heat at once, and if nobody comes heating goes back to eco after a waiting time. Rooms with their own schedule helper keep following it.",
    daysObserved: "Days observed",
    scheduleReady: "Suggestion available", scheduleNotReady: "Still collecting data",
    presenceHeat: "Presence per weekday (darker = at home more often)",
    suggestion: "Expected presence",
    noWindows: "no comfort period",
    learnedScheduleState: "Predictive heating",
    nextArrival: "Next expected arrival",
    occupancyTexts: { present: "somebody home", expected: "arrival expected", away: "nobody expected" },
    learnedScheduleNow: "Presence now",
    comfortNow: "Comfort", ecoNow: "Setback",
    weekdays: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    nightTitle: "Night and sleep",
    nightIntro: "At night all rooms go to their eco temperature. It is triggered by the night window, the sleep sensor or the learned night window. Only the sleep sensor teaches the pattern.",
    nightHeat: "Sleeping per weekday (darker = in bed more often)",
    nightWindows: "Learned night window",
    nightState: "Now", nightWindow: "Night window", nightSource: "Trigger", nightSince: "since",
    nightSensor: "Sleep sensor",
    nightSources: { none: "off", sensor: "sleep sensor", window: "night window", learned: "learned window" },
    sleeping: "Night setback", awake: "Day mode", noWindow: "not set",
    inBed: "in bed", outOfBed: "out of bed",
    vacationState: "Vacation", vacationAuto: "automatic", vacationScheduled: "scheduled",
    boilerSees: "Boiler sees demand", burnerLock: "Burner lock time", boilerPump: "Heating pump",
    boilerSeason: "Boiler mode", winter: "winter", summer: "summer",
    relayMismatch: "Relay and boiler feedback disagree",
    summerConflict: "Boiler is in summer mode although heating is needed",
    flowSuspect: "Flow pipe sensor deviates unusually from the boiler sensor",
    boilerFlow: "Flow boiler / pipe", boilerSpread: "Boiler spread", typical: "usual",
    log: "Change log", time: "Time", user: "User", parameter: "Parameter", oldValue: "old", newValue: "new",
    emptyLog: "No changes yet.", error: "Error",
  },
};

const PARAM_TEXT = {
  de: {
    start_threshold: ["Start-Schwelle (Gesamtbedarf)", "Gewichteter Bedarf aller Räume, ab dem der Kessel freigegeben wird.", "Seltener freigegeben, dafür mehr Wärme je Freigabe; Räume kühlen etwas stärker aus."],
    start_confirm: ["Bestätigungszeit", "So lange muss der Bedarf über der Start-Schwelle liegen.", "Kurze Bedarfsspitzen (z. B. Lüften) lösen keinen Start aus; Reaktion träger."],
    stop_threshold: ["Stopp-Schwelle (Gesamtbedarf)", "Unter diesem Bedarf endet die Freigabe.", "Freigabe endet früher."],
    immediate_start_deficit: ["Sofortstart ab Raumdefizit", "Liegt ein Raum so weit unter Soll, startet der Kessel ohne Bestätigung.", "Seltener Sofortstarts, einzelne kalte Räume warten länger."],
    persistent_deficit: ["Start bei anhaltendem Raumdefizit", "Ein einzelner Raum, der so weit unter Soll bleibt, startet den Kessel nach der eingestellten Dauer.", "Seltener Starts durch einzelne kühle Räume."],
    max_deficit_release: ["Max. Freigabedauer für einen kalten Raum", "Hält nur ein kalter Raum die Freigabe, obwohl der Gesamtbedarf unter der Start-Schwelle liegt, endet sie nach dieser Dauer. 0 schaltet die Begrenzung aus.", "Weniger lange Läufe für einen einzelnen Raum; der Raum bleibt länger kalt."],
    deficit_release_pause: ["Pause nach Freigabe für kalten Raum", "So lange startet ein einzelner kalter Raum nach der Höchstdauer keine neue Freigabe. Bedarf über der Start-Schwelle ist nicht betroffen.", "Weniger Starts für einen Raum; der Raum wartet länger."],
    persistent_deficit_time: ["Dauer bis zum Start bei anhaltendem Defizit", "So lange muss das Defizit ohne Unterbrechung anhalten. 0 schaltet die Funktion aus.", "Einzelne kalte Räume warten länger auf Wärme."],
    no_response_time: ["Max. Freigabezeit ohne Erwärmung", "Wird ein kalter Raum trotz Freigabe so lange nicht wärmer, gilt er als nicht heizend und löst keinen Kesselstart mehr aus. 0 schaltet die Prüfung aus.", "Ein defektes Gerät hält den Kessel nicht mehr an; ein träger Raum wird früher ausgeschlossen."],
    no_response_rise: ["Mindest-Erwärmung", "So viel muss die Temperatur seit dem Tiefstwert steigen, damit der Raum als heizend gilt.", "Größerer Wert: Räume werden eher als nicht heizend erkannt."],
    battery_low_threshold: ["Batterie schwach ab", "Batteriesensoren in Prozent an den Geräten der Thermostate, Ventile und Raumsensoren melden darunter eine schwache Batterie.", "Höherer Wert: frühere Warnung."],
    deficit_full_scale: ["Defizit für 100 % Raumbedarf", "Umrechnung Temperaturdefizit in Raumbedarf.", "Defizite wirken schwächer, die Ventilöffnung dominiert."],
    min_run: ["Mindest-Freigabedauer", "Kürzeste Dauer einer Freigabe. Das Relais gibt den Kessel nur frei; Brenner, Modulation und Sperrzeit regelt der Kessel selbst.", "Weniger Freigaben, mögliche Überschwinger der Raumtemperatur."],
    min_pause: ["Mindestpause zwischen Freigaben", "Kürzeste Pause zwischen zwei Freigaben.", "Weniger Freigaben, längere Wartezeit bei neuem Bedarf."],
    max_burner_starts_per_release: ["Max. Brennerstarts je Freigabe", "Zündet der Brenner so oft innerhalb einer Freigabe und ist wieder aus, endet die Freigabe (Schutz vor Takten). 0 schaltet die Funktion aus. Braucht einen Brenner-Sensor oder den Gaszähler.", "Weniger Brennertakten; ein kalter Raum kann länger warten."],
    max_starts_per_hour: ["Max. Freigaben pro Stunde", "Harte Obergrenze für Freigaben. Die Brennerstarts innerhalb einer Freigabe begrenzt der Kessel mit seiner Sperrzeit.", "Mehr Flexibilität, mehr Brennerstarts."],
    finish_burner_cycle: ["Laufenden Brenner nicht abschalten", "Soll die Freigabe enden, während der Brenner brennt, wird das Ende des Brennerlaufs abgewartet. Ein abgebrochener Brennerlauf kostet einen Start ohne Nutzen.", null],
    finish_timeout: ["Höchstens so lange warten", "Längste Wartezeit auf das Ende des Brennerlaufs.", "Brennerläufe werden auch bei langem Nachheizen zu Ende geführt."],
    end_after_burner_cycle: ["Nach Brennerlauf bei geringem Bedarf beenden", "Endet ein Brennerlauf und liegt der Bedarf unter der Start-Schwelle, endet die Freigabe. Sonst zündet der Kessel nach seiner Sperrzeit für einen Rest-Bedarf erneut.", null],
    heating_limit: ["Heizgrenze", "Über dieser geglätteten Außentemperatur bleibt der Kessel aus (außer Komfort, Frostschutz oder kalte Vorhersage).", "Heizt auch an milderen Tagen."],
    outdoor_smoothing: ["Glättung Außentemperatur", "Zeitkonstante der Glättung für die Heizgrenze.", "Kurze Warm- oder Kaltphasen ändern den Modus weniger."],
    frost_limit: ["Frostschutz-Raumtemperatur", "Unterschreitet ein Raum diesen Wert, heizt der Kessel immer.", "Frostschutz greift früher."],
    max_flow_temperature: ["Max. Vorlauftemperatur", "Darüber sofortige Abschaltung.", "Abschaltung erst bei höherer Temperatur."],
    stale_after: ["Werte veraltet nach", "Ältere Messwerte werden ignoriert.", "Toleranter bei selten sendenden Sensoren, erkennt Ausfälle später."],
    manual_override: ["Pause nach manuellem Schalten", "So lange respektiert die Automatik ein manuelles Schalten des Relais.", "Längere Übersteuerung durch den Nutzer."],
    burner_flow_threshold: ["Brenner-an-Schwelle Gasdurchfluss", "Ab diesem Durchfluss gilt der Brenner als an.", "Kurzes Zünden oder Nachlaufen wird nicht als Start gezählt."],
    calorific_value: ["Brennwert Hs", "Brennwert laut Gasabrechnung.", "Mehr kWh je m³ (gilt für ab jetzt erfassten Verbrauch)."],
    z_factor: ["Zustandszahl", "Umrechnung des gemessenen Volumens auf Normbedingungen, siehe Gasabrechnung.", "Mehr kWh je m³."],
    burner_max_power: ["Nennbelastung (Typenschild)", "Maximale Belastung Q (Hi) in kW. Grundlage der Modulationsanzeige, 0 = unbekannt.", "Angezeigte Modulation sinkt."],
    condensing_return_limit: ["Rücklaufgrenze Brennwertnutzung", "Unter dieser Rücklauftemperatur gilt der Betrieb als kondensierend.", "Brennwertnutzung wird großzügiger bewertet."],
    default_comfort: ["Standard-Komforttemperatur", "Anfangswert für neue Räume, je Raum änderbar.", "Neue Räume starten wärmer."],
    default_eco: ["Standard-Eco-Temperatur", "Anfangswert der Absenkung für neue Räume.", "Neue Räume senken weniger ab."],
    vacation_temperature: ["Urlaubstemperatur", "Solltemperatur aller Räume im Urlaub.", "Wärmer im Urlaub, mehr Verbrauch."],
    frost_temperature: ["Frostschutz-Sollwert", "Solltemperatur ausgeschalteter Räume oder bei Modus Aus/Frostschutz.", "Mehr Schutz, mehr Verbrauch."],
    window_temperature: ["Temperatur bei offenem Fenster", "Solltemperatur, solange ein Fenster offen ist.", "Weniger Absenkung beim Lüften."],
    boost_temperature: ["Boost-Temperatur", "Solltemperatur während eines Boosts.", "Schnelleres Aufheizen, mehr Verbrauch."],
    boost_duration: ["Boost-Dauer", "Standarddauer eines Boosts.", "Längerer Boost."],
    override_duration: ["Dauer manueller Übersteuerung", "Manuelle Solltemperatur gilt so lange oder bis zum nächsten Zeitplanwechsel.", "Handänderungen bleiben länger bestehen."],
    write_interval: ["Mindestabstand Schreibvorgänge", "Nachführung der Thermostate höchstens so oft; Sollwertwechsel sofort.", "Schont Batterien und Funk, Korrekturen folgen langsamer."],
    compensation_max: ["Max. Sensorkorrektur", "Begrenzt die Korrektur zwischen Thermostat- und Raumsensor-Temperatur.", "Größere Abweichungen werden ausgeglichen."],
    duty_cycle_limit: ["Duty-Cycle-Grenze", "Oberhalb keine automatischen Schreibvorgänge.", "Mehr Schreibvorgänge bei hoher Funklast."],
    force_manual_mode: ["Thermostate auf manuell stellen", "Verhindert, dass eigene Zeitprofile der Thermostate gegensteuern.", null],
    adopt_trv_changes: ["Änderungen am Thermostat übernehmen", "Von Hand verstellte Thermostate werden zur vorübergehenden Raumübersteuerung.", null],
    sleep_confirm: ["Bestätigungszeit Einschlafen", "So lange muss der Schlafsensor Schlafen melden, bevor abgesenkt wird.", "Später absenken, dafür keine Fehlauslösung beim kurzen Hinlegen."],
    wake_confirm: ["Bestätigungszeit Aufstehen", "So lange muss der Sensor wach melden, bevor wieder geheizt wird. Beendet die Nacht auch im Nachtfenster.", "Nächtliche Gänge beenden die Absenkung nicht, dafür heizt es morgens später an."],
    learned_night: ["Gelerntes Nachtfenster verwenden", "Nutzt das aus dem Schlafsensor gelernte Nachtfenster, sobald genug Tage beobachtet sind.", null],
    usage_hold: ["Nachlaufzeit Nutzung", "So lange gilt ein Raum nach der letzten Aktivität noch als genutzt.", "Der Raum bleibt länger auf Komfort, weniger Takten bei kurzen Pausen."],
    usage_in_eco: ["Nutzung hebt Absenkung auf", "Ein genutzter Raum wird auch in Absenkphasen auf Komforttemperatur geheizt.", null],
    auto_vacation: ["Urlaub automatisch erkennen", "Ist lange niemand zu Hause, schaltet HeatConductor selbst in den Urlaubsmodus.", null],
    auto_vacation_after: ["Urlaub starten nach", "So lange muss niemand zu Hause sein, bis der Urlaubsmodus startet.", "Der Urlaubsmodus greift später, dafür seltener versehentlich."],
    auto_vacation_return: ["Urlaub beenden nach Rückkehr", "So lange muss wieder jemand zu Hause sein, bis der Urlaubsmodus endet.", "Kurze Besuche beenden den Urlaub nicht, dafür heizt es nach der Rückkehr später an."],
    curve_setting: ["Eingestellte Heizkurve", "Kurvennummer am Kesselregler (z. B. 1,4). Damit zeigt die Heizkurven-Empfehlung eine Kurvennummer. 0 = unbekannt.", null],
    curve_target_valve: ["Ziel-Ventilöffnung Engpass-Raum", "Die Heizkurven-Empfehlung legt die Kurve so, dass der am weitesten geöffnete Raum etwa so weit offen ist.", "Empfiehlt eine niedrigere Kurve; Räume brauchen weiter geöffnete Ventile."],
    arrival_grace: ["Auf erwartete Ankunft warten", "So lange bleibt es nach dem erwarteten Heimkommen warm, auch wenn noch niemand da ist. Kommt niemand, geht die Heizung danach auf Eco.", "Mehr Komfort bei Verspätung, mehr Verbrauch, wenn niemand kommt."],
    default_preheat: ["Vorheizzeit ohne Lernwerte", "Vorlauf vor der erwarteten Ankunft, solange die Aufheizrate eines Raums noch nicht gelernt ist.", "Räume sind sicherer warm, heizen aber länger vor."],
    wake_preheat: ["Vor dem Aufstehen aufwärmen", "Endet das Nachtfenster, werden die Räume so früh aufgeheizt, dass sie zum Aufstehen warm sind.", null],
    optimum_start: ["Optimaler Start", "Heizt früh genug, damit zum Zeitplanbeginn die Komforttemperatur erreicht ist.", null],
    optimum_start_max_lead: ["Max. Vorlaufzeit optimaler Start", "Längste Zeit, die vor Zeitplanbeginn geheizt wird.", "Früherer Start bei großem Temperaturabstand."],
    residual_heat: ["Freigabe beenden, wenn alle Räume über Soll", "Beendet die Freigabe, wenn alle Räume über ihrem Sollwert liegen und der Gesamtbedarf unter der Start-Schwelle ist.", null],
    use_forecast: ["Wettervorhersage nutzen", "Kalte Vorhersagen heben die Heizgrenze auf und verlängern den optimalen Start.", null],
    opening_temperature: ["Öffnungstemperatur", "Diese Solltemperatur öffnet das Thermostat eines mitgeheizten Raums ganz. HeatConductor schreibt danach selbst wieder das normale Soll.", null],
    co_heat_reserve: ["Vorrat über Soll", "So weit darf ein Raum in seiner Komfortzeit über sein Soll geheizt werden.", "Längere Brennerläufe und seltener eigene Freigaben, aber Räume sind wärmer als nötig."],
    co_heat_horizon: ["Horizont", "So lange soll ein mitgeheizter Raum ohne eigenen Wärmebedarf auskommen. Räume, die innerhalb dieser Zeit Bedarf hätten, heizen mit.", "Mehr Räume heizen mit, bis zum Vorrat."],
    preheat_pull: ["Vorheizen vorziehen um höchstens", "Ein Raum in Eco heizt mit, wenn sein eigenes Vorheizen vor dem Komfortbeginn höchstens so viel später ohnehin beginnen würde.", "Mehr Vorheizen fällt in laufende Freigaben, aber die Wärme muss länger gehalten werden."],
    residual_use: ["Restwärme nach der Freigabe nutzen", "Nach dem Ende der Freigabe bleiben Räume offen, solange die Pumpe nachläuft und der Vorlauf noch warm ist.", null],
    residual_max: ["Restwärme höchstens", "Längste Zeit für die Restwärme nach einer Freigabe.", "Mehr Restwärme wird genutzt, Ventile bleiben länger offen."],
    target_burner_run: ["Ziel-Brennerlaufzeit", "So lange soll ein Brennerlauf mindestens dauern. Daraus folgt, wie viele Heizkörper offen sein müssen.", "Mehr Räume heizen mit, dafür weniger Brennerstarts."],
    default_sink: ["Offene Heizkörper ohne Lernwerte", "Voll offene Heizkörper, die der Kessel für die Ziel-Brennerlaufzeit braucht, solange das noch nicht gelernt ist.", "Mehr Räume heizen mit, solange nichts gelernt ist."],
    bundle_wait: ["Start bündeln, höchstens warten", "Reicht die offene Heizfläche nicht und braucht ein weiterer Raum bald Wärme, wartet der Start so lange auf ihn. 0 schaltet das Bündeln aus.", "Weniger Starts, aber der erste Raum wartet länger auf Wärme."],
    co_heat_max_per_day: ["Mitheizen je Raum und Tag höchstens", "Schont Batterien und Funk: jedes Mitheizen kostet zwei Befehle je Thermostat.", "Mehr Mitheizen möglich, mehr Funkverkehr."],
    shutter_close_temp: ["Rollläden schließen unter", "Fällt die geglättete Außentemperatur unter diesen Wert, schließen die Rollläden (Anfangswert neuer Räume, je Raum änderbar).", "Rollläden schließen schon bei milderem Wetter."],
    shutter_open_temp: ["Rollläden öffnen über", "Über diesem Wert öffnen die Rollläden wieder (Anfangswert neuer Räume). Dazwischen bleibt der letzte Wunsch bestehen.", "Rollläden bleiben länger zu."],
    shutter_close_position: ["Position wenn geschlossen", "0 % ganz zu, z. B. 10 % lässt einen Lüftungsspalt (Anfangswert neuer Räume).", "Rollläden bleiben weiter offen."],
    shutter_wind_threshold: ["Windgrenze", "Ist in den nächsten 12 h Wind in dieser Stärke vorhergesagt, steigen Schließ- und Öffnungsgrenze.", "Wind zählt erst bei stärkerem Wind."],
    shutter_wind_offset: ["Zuschlag bei Wind", "So viele Kelvin werden bei Wind auf die Grenzen addiert, weil der Raum dann schneller auskühlt.", "Bei Wind schließen die Rollläden früher."],
    shutter_sun_min_elevation: ["Mindest-Sonnenhöhe", "Ab dieser Sonnenhöhe scheint die Sonne nutzbar auf die Fassade; die Rollläden bleiben dann auch bei Frost offen.", "Die Sonne wird erst später genutzt."],
    shutter_sun_tolerance: ["Fassaden-Toleranz", "So weit darf die Sonne seitlich von der Fassadenrichtung des Raums abweichen.", "Die Sonne wird auch bei schrägem Einfall genutzt."],
    shutter_sun_min_ratio: ["Mindest-Sonnenstärke (PV)", "Ist eine PV-Leistung eingerichtet, muss sie so viel Prozent der PV-Spitzenleistung erreichen, sonst gilt es als bewölkt.", "Die Sonne wird erst bei klarem Himmel genutzt."],
    solar_reference: ["PV-Spitzenleistung (Sonnen-Proxy)", "Räume mit Sonnengewinnen ignorieren ihr Defizit ab 40 % dieser Leistung. 0 = aus.", "Sonnen-Proxy greift erst bei stärkerer Sonne."],
  },
  en: {
    start_threshold: ["Start threshold (total demand)", "Weighted demand of all rooms from which the boiler is released.", "Released less often, more heat per release; rooms cool down a little more."],
    start_confirm: ["Confirmation time", "Demand must stay above the start threshold this long.", "Short spikes (e.g. airing) do not start the boiler; slower reaction."],
    stop_threshold: ["Stop threshold (total demand)", "Below this demand the release ends.", "The release ends earlier."],
    immediate_start_deficit: ["Immediate start at room deficit", "A room this far below target starts the boiler without confirmation.", "Fewer immediate starts, single cold rooms wait longer."],
    persistent_deficit: ["Start at persistent room deficit", "A single room staying this far below target starts the boiler after the set time.", "Fewer starts caused by a single cool room."],
    max_deficit_release: ["Max release time for a cold room", "If only a cold room holds the release while total demand is below the start threshold, the release ends after this time. 0 switches the limit off.", "Fewer long runs for a single room; that room stays cold longer."],
    deficit_release_pause: ["Pause after release for a cold room", "For this long a single cold room cannot start a new release after the maximum time. Demand above the start threshold is not affected.", "Fewer starts for one room; it waits longer."],
    persistent_deficit_time: ["Time until start at persistent deficit", "How long the deficit must last without interruption. 0 switches the feature off.", "Single cold rooms wait longer for heat."],
    no_response_time: ["Max release time without warming", "If a cold room does not get warmer for this long despite the release, it counts as not responding and no longer triggers a boiler start. 0 switches the check off.", "A broken device no longer holds the boiler; a sluggish room is excluded sooner."],
    no_response_rise: ["Minimum warming", "The temperature must rise this much above its lowest value for the room to count as heating.", "Larger value: rooms are flagged as not heating more readily."],
    battery_low_threshold: ["Battery low at or below", "Battery sensors in percent on the devices of thermostats, valves and room sensors report a low battery at or below this value.", "Higher value: earlier warning."],
    deficit_full_scale: ["Deficit for 100 % room demand", "Conversion from temperature deficit to room demand.", "Deficits count less, valve opening dominates."],
    min_run: ["Minimum release time", "Shortest duration of a release. The relay only releases the boiler; burner, modulation and anti-cycling lock are up to the boiler.", "Fewer releases, possible temperature overshoot."],
    min_pause: ["Minimum pause between releases", "Shortest pause between two releases.", "Fewer releases, longer wait for new demand."],
    max_burner_starts_per_release: ["Max burner starts per release", "If the burner has fired this often within one release and is off again, the release ends (short-cycle protection). 0 switches it off. Needs a burner sensor or gas meter.", "Less burner cycling; a cold room may wait longer."],
    max_starts_per_hour: ["Max releases per hour", "Hard limit for releases. Burner starts within a release are limited by the boiler's own lock time.", "More flexibility, more burner starts."],
    finish_burner_cycle: ["Do not cut a running burner", "If the release should end while the burner fires, the end of the burner cycle is awaited. A cut burner run costs a start without benefit.", null],
    finish_timeout: ["Wait at most", "Longest wait for the burner cycle to end.", "Burner cycles are finished even when they run long."],
    end_after_burner_cycle: ["End after burner cycle when demand is low", "When a burner cycle ends and the demand is below the start threshold, the release ends. Otherwise the boiler fires again after its lock time for a remaining demand.", null],
    heating_limit: ["Heating limit", "Above this smoothed outdoor temperature the boiler stays off (except comfort, frost protection or cold forecast).", "Heats on milder days too."],
    outdoor_smoothing: ["Outdoor smoothing", "Time constant of the smoothing used for the heating limit.", "Short warm or cold spells change the mode less."],
    frost_limit: ["Frost protection room temperature", "If a room falls below, the boiler always heats.", "Frost protection acts earlier."],
    max_flow_temperature: ["Max flow temperature", "Immediate shutdown above.", "Shutdown only at a higher temperature."],
    stale_after: ["Values outdated after", "Older readings are ignored.", "More tolerant with rarely reporting sensors, detects failures later."],
    manual_override: ["Pause after manual switching", "How long automation respects manual relay switching.", "Longer manual override."],
    burner_flow_threshold: ["Burner-on gas flow", "Gas flow from which the burner counts as on.", "Short ignitions are not counted as starts."],
    calorific_value: ["Calorific value Hs", "From the gas bill.", "More kWh per m³ (for consumption recorded from now on)."],
    z_factor: ["Conversion factor", "Converts metered volume to standard conditions, see gas bill.", "More kWh per m³."],
    burner_max_power: ["Rated load (type plate)", "Maximum load Q (Hi) in kW, basis of modulation. 0 = unknown.", "Displayed modulation decreases."],
    condensing_return_limit: ["Return limit for condensing", "Below this return temperature operation counts as condensing.", "Condensing is rated more generously."],
    default_comfort: ["Default comfort temperature", "Initial value for new rooms, adjustable per room.", "New rooms start warmer."],
    default_eco: ["Default eco temperature", "Initial setback for new rooms.", "New rooms set back less."],
    vacation_temperature: ["Vacation temperature", "Target of all rooms during a vacation.", "Warmer during vacation, more consumption."],
    frost_temperature: ["Frost protection setpoint", "Target of switched-off rooms or in mode off/frost protection.", "More protection, more consumption."],
    window_temperature: ["Window open temperature", "Target while a window is open.", "Less setback while airing."],
    boost_temperature: ["Boost temperature", "Target during a boost.", "Faster heat-up, more consumption."],
    boost_duration: ["Boost duration", "Default duration of a boost.", "Longer boost."],
    override_duration: ["Manual override duration", "A manual target lasts this long or until the next schedule change.", "Manual changes last longer."],
    write_interval: ["Minimum write interval", "Thermostat corrections at most this often; target changes immediately.", "Saves batteries and radio, corrections follow slower."],
    compensation_max: ["Max sensor compensation", "Limits the correction between thermostat and room sensor.", "Larger differences are compensated."],
    duty_cycle_limit: ["Duty cycle limit", "No automatic writes above.", "More writes despite high radio load."],
    force_manual_mode: ["Switch thermostats to manual", "Prevents thermostat schedules from working against HeatConductor.", null],
    adopt_trv_changes: ["Adopt changes at the thermostat", "Manually turned thermostats become a temporary room override.", null],
    sleep_confirm: ["Confirmation time for falling asleep", "How long the sleep sensor has to report sleep before the setback starts.", "Sets back later, but a short lie-down does not trigger it."],
    wake_confirm: ["Confirmation time for getting up", "How long the sensor has to report awake before heating resumes. Also ends the night inside the night window.", "Nightly trips do not end the setback, but heating starts later in the morning."],
    learned_night: ["Use the learned night window", "Follows the night window learned from the sleep sensor once enough days have been observed.", null],
    usage_hold: ["Usage hold time", "How long a room still counts as in use after the last activity.", "The room stays at comfort longer, less cycling during short breaks."],
    usage_in_eco: ["Usage overrides setback", "A room in use is heated to comfort during setback periods as well.", null],
    auto_vacation: ["Detect vacation automatically", "When nobody is at home for a long time, HeatConductor switches to vacation mode by itself.", null],
    auto_vacation_after: ["Start vacation after", "Nobody may be at home for this long before vacation mode starts.", "Vacation mode starts later but less often by accident."],
    auto_vacation_return: ["End vacation after return", "Somebody has to be at home this long before vacation mode ends.", "Short visits do not end the vacation, but heating starts later after the return."],
    curve_setting: ["Heating curve set", "Curve number at the boiler controller (e.g. 1.4). Lets the heating curve suggestion show a curve number. 0 = unknown.", null],
    curve_target_valve: ["Target valve opening of the bottleneck room", "The heating curve suggestion places the curve so that the most open room is about this far open.", "Suggests a lower curve; rooms need wider open valves."],
    arrival_grace: ["Wait for an expected arrival", "How long it stays warm after the expected arrival although nobody is there yet. If nobody comes, heating goes back to eco.", "More comfort when late, more consumption when nobody comes."],
    default_preheat: ["Preheat time without learned values", "Lead time before the expected arrival while a room's heat-up rate is not learned yet.", "Rooms are warm more reliably but preheat longer."],
    wake_preheat: ["Warm up before getting up", "When the night window ends, the rooms are heated early enough to be warm when people get up.", null],
    optimum_start: ["Optimum start", "Heats early enough to reach comfort temperature when the schedule begins.", null],
    optimum_start_max_lead: ["Max optimum start lead", "Longest heating time before the schedule begins.", "Earlier start for large temperature gaps."],
    residual_heat: ["End release when all rooms are above target", "Ends the release when all rooms are above their setpoint and the total demand is below the start threshold.", null],
    use_forecast: ["Use weather forecast", "Cold forecasts release the heating limit and extend optimum start.", null],
    opening_temperature: ["Opening temperature", "This target opens the thermostat of a co-heated room fully. HeatConductor writes the normal target back itself.", null],
    co_heat_reserve: ["Reserve above target", "How far a room may be heated above its target during its comfort period.", "Longer burner runs and fewer own releases, but rooms are warmer than needed."],
    co_heat_horizon: ["Horizon", "How long a co-heated room should last without demand of its own. Rooms that would need heat within this time are heated along.", "More rooms are heated along, up to the reserve."],
    preheat_pull: ["Pull preheating forward by at most", "A room in eco is heated along when its own preheating before the comfort period would start at most this much later anyway.", "More preheating falls into running releases, but the heat has to be held longer."],
    residual_use: ["Use residual heat after the release", "After the release rooms stay open while the pump runs on and the flow is still warm.", null],
    residual_max: ["Residual heat at most", "Longest time for using the residual heat after a release.", "More residual heat is used, valves stay open longer."],
    target_burner_run: ["Target burner run", "A burner run should last at least this long. This decides how many radiators have to be open.", "More rooms are heated along, fewer burner starts."],
    default_sink: ["Open radiators without learned values", "Fully open radiators the boiler needs for the target burner run, until this is learned.", "More rooms are heated along while nothing is learned."],
    bundle_wait: ["Bundle starts, wait at most", "If the open heating surface is too small and another room needs heat soon, the start waits this long for it. 0 turns bundling off.", "Fewer starts, but the first room waits longer for heat."],
    co_heat_max_per_day: ["Co-heats per room and day at most", "Saves batteries and radio: every co-heat costs two commands per thermostat.", "More co-heating possible, more radio traffic."],
    shutter_close_temp: ["Close shutters below", "If the smoothed outdoor temperature falls below this value the shutters close (initial value of new rooms, adjustable per room).", "Shutters close in milder weather already."],
    shutter_open_temp: ["Open shutters above", "Above this value the shutters open again (initial value of new rooms). In between the last wish stays.", "Shutters stay closed longer."],
    shutter_close_position: ["Position when closed", "0 % is fully closed, e.g. 10 % leaves a ventilation slit (initial value of new rooms).", "Shutters stay more open."],
    shutter_wind_threshold: ["Wind limit", "If wind of this strength is forecast for the next 12 h the close and open thresholds rise.", "Wind only counts at stronger wind."],
    shutter_wind_offset: ["Wind offset", "This many kelvin are added to the thresholds in wind, because the room cools faster.", "Shutters close earlier in wind."],
    shutter_sun_min_elevation: ["Minimum sun elevation", "From this elevation the sun shines usefully on the facade; shutters stay open in frost then.", "The sun is used later."],
    shutter_sun_tolerance: ["Facade tolerance", "How far the sun may deviate sideways from the facade direction of the room.", "The sun is used at oblique angles too."],
    shutter_sun_min_ratio: ["Minimum sun strength (PV)", "With PV power configured it has to reach this percentage of the PV peak power, otherwise it counts as overcast.", "The sun is only used under a clear sky."],
    solar_reference: ["PV peak power (sun proxy)", "Rooms with solar gains ignore their deficit above 40 % of this power. 0 = off.", "Sun proxy only reacts to stronger sun."],
  },
};

const STATE_TEXT = {
  de: {
    starting: "Startet", off: "Aus", heating: "Freigegeben", frost_protection: "Frostschutz", summer: "Sommer",
    manual: "Manuell", disabled: "Deaktiviert", failsafe: "Sicherheitsabschaltung",
  },
  en: {
    starting: "Starting", off: "Off", heating: "Released", frost_protection: "Frost protection", summer: "Summer",
    manual: "Manual", disabled: "Disabled", failsafe: "Failsafe",
  },
};

const REASON_TEXT = {
  de: {
    startup: "Start, warte auf Daten", automation_disabled: "Automatik deaktiviert", manual_override: "Manuell geschaltet",
    relay_unavailable: "Relais nicht erreichbar", no_data: "Keine gültigen Raumdaten", overtemperature: "Vorlauf zu heiß",
    frost_protection: "Frostschutz", mode_off: "Modus Aus", frost_only: "Nur Frostschutz", summer_mode: "Heizgrenze überschritten",
    no_demand: "Kein Wärmebedarf", waiting_confirmation: "Bedarf wird bestätigt", waiting_min_pause: "Wartet auf Mindestpause zwischen Freigaben",
    waiting_max_starts: "Max. Freigaben pro Stunde erreicht", demand_start: "Freigabe wegen Wärmebedarf",
    deficit_start: "Freigabe wegen Temperaturdefizit", demand_continues: "Freigabe läuft, Bedarf besteht", min_runtime: "Mindest-Freigabedauer",
    persistent_deficit: "Raum anhaltend zu kalt",
    demand_satisfied: "Bedarf gedeckt", residual_heat: "Alle Räume über Soll",
    burner_finishing: "Brennerlauf wird zu Ende geführt", burner_cycle_done: "Brennerlauf beendet, Bedarf gering",
    cold_room_holds: "Kalter Raum hält Freigabe", burner_short_cycling: "Brenner taktet – Freigabe beendet",
    deficit_release_limit: "Höchstdauer für kalten Raum erreicht", waiting_deficit_pause: "Pause nach langer Freigabe für kalten Raum",
    bundling: "Start gebündelt, wartet auf weiteren Raum",
  },
  en: {
    startup: "Starting, waiting for data", automation_disabled: "Automation disabled", manual_override: "Switched manually",
    relay_unavailable: "Relay unavailable", no_data: "No valid room data", overtemperature: "Flow temperature too high",
    frost_protection: "Frost protection", mode_off: "Mode off", frost_only: "Frost protection only", summer_mode: "Heating limit exceeded",
    no_demand: "No heat demand", waiting_confirmation: "Confirming demand", waiting_min_pause: "Waiting for the pause between releases",
    waiting_max_starts: "Maximum releases per hour reached", demand_start: "Released on heat demand",
    deficit_start: "Released on temperature deficit", demand_continues: "Release running, demand continues", min_runtime: "Minimum release time",
    persistent_deficit: "Room persistently too cold",
    demand_satisfied: "Demand satisfied", residual_heat: "All rooms above target",
    burner_finishing: "Letting the burner cycle finish", burner_cycle_done: "Burner cycle done, demand low",
    cold_room_holds: "Cold room holds release", burner_short_cycling: "Burner short-cycling, release ended",
    deficit_release_limit: "Maximum time for a cold room reached", waiting_deficit_pause: "Pause after long release for a cold room",
    bundling: "Start bundled, waiting for another room",
  },
};

const SOURCE_TEXT = {
  de: {
    window: "Fenster offen", room_off: "Raum aus", boost: "Boost", override: "Manuell", mode_off: "Modus Aus",
    frost_protection: "Frostschutz", vacation: "Urlaub", away: "Abwesend (Modus)", eco: "Eco (Modus)", comfort: "Komfort (Modus)",
    absent: "Niemand zu Hause", no_schedule: "Kein Zeitplan", schedule_comfort: "Zeitplan Komfort", schedule_eco: "Zeitplan Eco",
    optimum_start: "Optimaler Start", usage_active: "Raum genutzt", usage_idle: "Raum ungenutzt",
    sleep: "Nachtabsenkung", present: "Jemand zu Hause", arrival_expected: "Ankunft erwartet",
    wake_preheat: "Aufwärmen vor dem Aufstehen",
  },
  en: {
    window: "Window open", room_off: "Room off", boost: "Boost", override: "Manual", mode_off: "Mode off",
    frost_protection: "Frost protection", vacation: "Vacation", away: "Away (mode)", eco: "Eco (mode)", comfort: "Comfort (mode)",
    absent: "Nobody home", no_schedule: "No schedule", schedule_comfort: "Schedule comfort", schedule_eco: "Schedule eco",
    optimum_start: "Optimum start", usage_active: "Room in use", usage_idle: "Room unused",
    sleep: "Night setback", present: "Somebody home", arrival_expected: "Arrival expected",
    wake_preheat: "Warming up before getting up",
  },
};

const SHUTTER_TEXT = {
  de: {
    wish: { open: "auf", closed: "zu", hold: "unverändert" },
    reason: {
      frost: "Frost", warm: "mild", evening_frost: "Frost erwartet", quiet: "Ruhezeit", sun: "Sonne",
      window_open: "Fenster offen", manual: "von Hand", disabled: "aus", no_data: "keine Daten",
      not_ours: "war schon zu", unavailable: "nicht erreichbar", idle: "—",
    },
  },
  en: {
    wish: { open: "open", closed: "closed", hold: "unchanged" },
    reason: {
      frost: "frost", warm: "mild", evening_frost: "frost expected", quiet: "quiet period", sun: "sun",
      window_open: "window open", manual: "by hand", disabled: "off", no_data: "no data",
      not_ours: "was closed already", unavailable: "unavailable", idle: "—",
    },
  },
};

const ROOM_STATUS_TEXT = {
  de: { ok: "OK", degraded: "Teilweise Daten", stale: "Keine Daten", window_open: "Fenster offen", monitor_only: "Nur überwacht" },
  en: { ok: "OK", degraded: "Partial data", stale: "No data", window_open: "Window open", monitor_only: "Monitor only" },
};

const ROOM_PROBLEM_TEXT = {
  de: { device_unavailable: "Gerät nicht erreichbar", battery_low: "Batterie schwach", not_responding: "wird nicht warm" },
  en: { device_unavailable: "Device unavailable", battery_low: "Battery low", not_responding: "not warming up" },
};

const COLORS = ["#ff5722", "#1e88e5", "#43a047", "#8e24aa", "#fdd835", "#00897b", "#6d4c41"];

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

function fmt(value, digits = 1, unit = "") {
  if (value === null || value === undefined || Number.isNaN(value)) return "–";
  return `${Number(value).toFixed(digits)}${unit ? " " + unit : ""}`;
}

/* ---------------------------------------------------------------- charts */

const BUCKET_MS = 5 * 60 * 1000;
// Every rendered time chart registers its data here, so the tooltip can look values up.
const CHART_REGISTRY = new Map();
let CHART_SEQ = 0;

/* Time-weighted mean per 5-minute bucket of a signal that holds its value until the
 * next change (Home Assistant history). Smooths sensor spikes without shifting edges. */
function aggregate(points, start, end, bucketMs = BUCKET_MS) {
  if (!points.length) return [];
  const rows = points.filter(([t]) => t < end).sort((a, b) => a[0] - b[0]);
  const out = [];
  let i = 0;
  let current = null;
  const first = Math.floor(Math.max(start, rows[0][0]) / bucketMs) * bucketMs;
  while (i < rows.length && rows[i][0] <= first) { current = rows[i][1]; i++; }
  for (let b = first; b < end; b += bucketMs) {
    const bEnd = Math.min(b + bucketMs, end);
    let sum = 0, weight = 0, t = b;
    while (i < rows.length && rows[i][0] < bEnd) {
      if (current !== null && Number.isFinite(current)) { sum += current * (rows[i][0] - t); weight += rows[i][0] - t; }
      t = rows[i][0];
      current = rows[i][1];
      i++;
    }
    if (current !== null && Number.isFinite(current)) { sum += current * (bEnd - t); weight += bEnd - t; }
    out.push([b + (bEnd - b) / 2, weight > 0 ? sum / weight : null]);
  }
  return out;
}

/* Value of a series at time t: held value for step series, nearest point otherwise. */
function valueAt(points, t, step) {
  if (!points.length) return null;
  let lo = 0, hi = points.length - 1;
  if (t < points[0][0]) return step ? null : points[0][1];
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (points[mid][0] <= t) lo = mid; else hi = mid - 1;
  }
  if (step || lo === points.length - 1) return points[lo][1];
  const next = points[lo + 1];
  return t - points[lo][0] <= next[0] - t ? points[lo][1] : next[1];
}

function timeChart({ series, height = 180, yUnit = "", thresholds = [], yMin, yMax, lang, yLabels = true }) {
  const width = 900;
  const pad = { l: 44, r: 12, t: 10, b: 24 };
  const all = series.flatMap((s) => s.points);
  if (!all.length) return "";
  const xs = all.map((p) => p[0]);
  const ys = all.map((p) => p[1]).filter((v) => v !== null && Number.isFinite(v));
  const x0 = Math.min(...xs);
  const x1 = Math.max(...xs);
  let lo = yMin ?? Math.min(...ys, ...thresholds.map((t) => t.value));
  let hi = yMax ?? Math.max(...ys, ...thresholds.map((t) => t.value));
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) return "";
  if (hi - lo < 1e-6) { hi += 1; lo -= 1; }
  const span = hi - lo;
  if (yMin === undefined) lo -= span * 0.05;
  if (yMax === undefined) hi += span * 0.05;
  const sx = (x) => pad.l + ((x - x0) / Math.max(x1 - x0, 1)) * (width - pad.l - pad.r);
  const sy = (y) => pad.t + (1 - (y - lo) / (hi - lo)) * (height - pad.t - pad.b);

  const grid = [];
  for (let i = 0; i <= 4; i++) {
    const v = lo + ((hi - lo) * i) / 4;
    const y = sy(v);
    grid.push(`<line x1="${pad.l}" x2="${width - pad.r}" y1="${y}" y2="${y}" class="grid"/>`);
    if (yLabels) grid.push(`<text x="${pad.l - 6}" y="${y + 4}" class="axis" text-anchor="end">${esc(fmt(v, span < 5 ? 1 : 0))}</text>`);
  }
  const ticks = 6;
  for (let i = 0; i <= ticks; i++) {
    const t = x0 + ((x1 - x0) * i) / ticks;
    const d = new Date(t);
    const label = x1 - x0 > 2 * 86400000
      ? d.toLocaleDateString(lang, { weekday: "short", day: "numeric" })
      : d.toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" });
    grid.push(`<text x="${sx(t)}" y="${height - 6}" class="axis" text-anchor="middle">${esc(label)}</text>`);
  }
  const lines = series.map((s, i) => {
    const color = s.color || COLORS[i % COLORS.length];
    let d = "";
    let prev = null;
    for (const [x, y] of s.points) {
      if (y === null || !Number.isFinite(y)) { prev = null; continue; }
      if (prev === null) d += `M${sx(x)},${sy(y)}`;
      else if (s.step) d += `H${sx(x)}V${sy(y)}`;
      else d += `L${sx(x)},${sy(y)}`;
      prev = y;
    }
    if (s.step && s.points.length && prev !== null) d += `H${sx(x1)}`;
    const fill = s.area ? `<path d="${d}V${sy(lo)}H${sx(s.points[0][0])}Z" fill="${color}" opacity="0.15"/>` : "";
    return `${fill}<path d="${d}" fill="none" stroke="${color}" stroke-width="${s.width || 2}"/>`;
  });
  const marks = thresholds.map((t, i) =>
    `<line x1="${pad.l}" x2="${width - pad.r}" y1="${sy(t.value)}" y2="${sy(t.value)}" stroke="${t.color}" stroke-dasharray="6 4"/>` +
    `<text x="${i % 2 ? pad.l + 4 : width - pad.r - 4}" y="${sy(t.value) - 4}" class="axis" text-anchor="${i % 2 ? "start" : "end"}" fill="${t.color}">${esc(t.label)}</text>`);
  const legend = series.map((s, i) =>
    `<span class="legend"><i style="background:${s.color || COLORS[i % COLORS.length]}"></i>${esc(s.name)}</span>`).join("");
  const id = `c${++CHART_SEQ}`;
  CHART_REGISTRY.set(id, {
    series: series.map((s, i) => ({ ...s, color: s.color || COLORS[i % COLORS.length] })),
    x0, x1, width, pad, yUnit, lang,
  });
  const cursor = `<line class="cursor" x1="0" x2="0" y1="${pad.t}" y2="${height - pad.b}" visibility="hidden"/>`;
  return `<div class="chart hover" data-chart="${id}"><svg viewBox="0 0 ${width} ${height}" preserveAspectRatio="none">${grid.join("")}${marks.join("")}${lines.join("")}${cursor}</svg><div class="tip" hidden></div><div class="legends">${legend}${yUnit ? `<span class="legend unit">${esc(yUnit)}</span>` : ""}</div></div>`;
}

function scatterChart({ points, xLabel, yLabel, line = null, suggestion = null, height = 200 }) {
  if (!points || !points.length) return "";
  const width = 420;
  const pad = { l: 44, r: 10, t: 10, b: 34 };
  const xs = points.map((p) => p[0]);
  const ys = points.map((p) => p[1]);
  let x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  if (x1 - x0 < 1e-6) { x0 -= 1; x1 += 1; }
  // Keep both lines inside the chart.
  for (const l of [line, suggestion]) {
    if (!l) continue;
    const ends = [l[0] * x0 + l[1], l[0] * x1 + l[1]];
    y0 = Math.min(y0, ...ends);
    y1 = Math.max(y1, ...ends);
  }
  if (y1 - y0 < 1e-6) { y0 -= 1; y1 += 1; }
  const sx = (x) => pad.l + ((x - x0) / (x1 - x0)) * (width - pad.l - pad.r);
  const sy = (y) => pad.t + (1 - (y - y0) / (y1 - y0)) * (height - pad.t - pad.b);
  const dots = points.map((p) => `<circle cx="${sx(p[0])}" cy="${sy(p[1])}" r="3" class="dot"/>`).join("");
  let fit = "";
  if (line) {
    const [a, b] = line;
    fit = `<line x1="${sx(x0)}" y1="${sy(a * x0 + b)}" x2="${sx(x1)}" y2="${sy(a * x1 + b)}" class="fit"/>`;
  }
  if (suggestion) {
    const [a, b] = suggestion;
    fit += `<line x1="${sx(x0)}" y1="${sy(a * x0 + b)}" x2="${sx(x1)}" y2="${sy(a * x1 + b)}" class="fit suggestion"/>`;
  }
  const axes = [
    `<text x="${pad.l - 6}" y="${sy(y1) + 4}" class="axis" text-anchor="end">${esc(fmt(y1))}</text>`,
    `<text x="${pad.l - 6}" y="${sy(y0)}" class="axis" text-anchor="end">${esc(fmt(y0))}</text>`,
    `<text x="${sx(x0)}" y="${height - 18}" class="axis">${esc(fmt(x0))}</text>`,
    `<text x="${sx(x1)}" y="${height - 18}" class="axis" text-anchor="end">${esc(fmt(x1))}</text>`,
    `<text x="${(width + pad.l) / 2}" y="${height - 4}" class="axis" text-anchor="middle">${esc(xLabel)}</text>`,
    `<line x1="${pad.l}" y1="${height - pad.b}" x2="${width - pad.r}" y2="${height - pad.b}" class="grid"/>`,
    `<line x1="${pad.l}" y1="${pad.t}" x2="${pad.l}" y2="${height - pad.b}" class="grid"/>`,
  ];
  return `<div class="chart small"><div class="chart-title">${esc(yLabel)}</div><svg viewBox="0 0 ${width} ${height}">${axes.join("")}${fit}${dots}</svg></div>`;
}

/* Weekly presence heatmap: one row per weekday, one cell per time slot. */
function presenceChart({ grid, slotMinutes, days }) {
  const slots = grid[0].length;
  const cell = 14;
  const rowHeight = 22;
  const left = 34;
  const top = 16;
  const width = left + slots * cell + 8;
  const height = top + grid.length * rowHeight + 18;
  const cells = grid.map((day, d) => day.map((value, i) => {
    const x = left + i * cell;
    const y = top + d * rowHeight;
    const known = value !== null && value !== undefined;
    const fill = known ? `rgba(255,138,0,${(0.08 + 0.92 * value).toFixed(3)})` : "rgba(128,128,128,0.12)";
    const label = known ? `${days[d]} ${String(Math.floor(i * slotMinutes / 60)).padStart(2, "0")}:${String((i * slotMinutes) % 60).padStart(2, "0")} – ${Math.round(value * 100)} %` : "";
    return `<rect x="${x}" y="${y}" width="${cell - 1}" height="${rowHeight - 3}" fill="${fill}"><title>${esc(label)}</title></rect>`;
  }).join("")).join("");
  const rowLabels = grid.map((_day, d) =>
    `<text x="${left - 6}" y="${top + d * rowHeight + rowHeight / 2}" class="axis" text-anchor="end" dominant-baseline="middle">${esc(days[d].slice(0, 2))}</text>`).join("");
  const hours = [];
  for (let hour = 0; hour <= 24; hour += 3) {
    const x = left + (hour * 60 / slotMinutes) * cell;
    hours.push(`<text x="${x}" y="${height - 4}" class="axis" text-anchor="middle">${hour}</text>`);
  }
  return `<div class="chart"><svg viewBox="0 0 ${width} ${height}">${cells}${rowLabels}${hours.join("")}</svg></div>`;
}

function barChart({ values, labels, title, height = 150 }) {
  const width = 420;
  const max = Math.max(1, ...values);
  const bw = (width - 20) / values.length;
  const bars = values.map((v, i) => {
    const h = (v / max) * (height - 40);
    const x = 10 + i * bw;
    return `<rect x="${x + 4}" y="${height - 24 - h}" width="${bw - 8}" height="${h}" class="bar"/>` +
      `<text x="${x + bw / 2}" y="${height - 28 - h}" class="axis" text-anchor="middle">${v}</text>` +
      `<text x="${x + bw / 2}" y="${height - 8}" class="axis" text-anchor="middle">${esc(labels[i])}</text>`;
  }).join("");
  return `<div class="chart small"><div class="chart-title">${esc(title)}</div><svg viewBox="0 0 ${width} ${height}">${bars}</svg></div>`;
}

/* ----------------------------------------------------------------- panel */

class HeatConductorPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._tab = "overview";
    this._state = null;
    this._params = null;
    this._draft = {};
    this._learning = null;
    this._changelog = null;
    this._history = null;
    this._historyRange = 24;
    this._simulation = null;
    this._simHours = 24;
    this._busy = false;
    this._exp = null;
    this._message = null;
    this._error = null;
    this._timer = null;
    this.shadowRoot.addEventListener("click", (e) => this._onClick(e));
    this.shadowRoot.addEventListener("change", (e) => this._onChange(e));
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    if (first) this._init();
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) { menu.hass = hass; menu.narrow = this._narrow; }
  }

  set narrow(value) {
    this._narrow = value;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu) menu.narrow = value;
  }

  set panel(value) { this._panel = value; }
  set route(value) { this._route = value; }

  connectedCallback() {
    if (this._hass && !this._timer) this._startTimer();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._timer = null;
  }

  get lang() {
    return (this._hass?.language || "en").startsWith("de") ? "de" : "en";
  }

  t(path) {
    return path.split(".").reduce((o, k) => (o ? o[k] : undefined), I18N[this.lang]) ?? path;
  }

  get isAdmin() {
    return Boolean(this._hass?.user?.is_admin);
  }

  async _ws(message) {
    return this._hass.callWS(message);
  }

  async _init() {
    this._render();
    this._startTimer();
    await this._loadState();
    await this._loadHistory();
  }

  _startTimer() {
    clearInterval(this._timer);
    this._timer = setInterval(() => {
      if (this._tab === "overview") this._loadState();
    }, 15000);
  }

  async _loadState() {
    try {
      this._state = await this._ws({ type: "heat_conductor/state" });
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _loadParams() {
    try {
      this._params = await this._ws({ type: "heat_conductor/params" });
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _loadLearning() {
    try {
      this._learning = await this._ws({ type: "heat_conductor/learning" });
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _loadChangelog() {
    try {
      this._changelog = (await this._ws({ type: "heat_conductor/changelog" })).entries;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._render();
  }

  async _loadHistory() {
    if (!this._state) return;
    const map = { ...this._state.history_entities };
    for (const room of this._state.rooms) {
      if (room.temperature_entity) map[`room_${room.room_id}`] = room.temperature_entity;
    }
    const ids = Object.values(map).filter(Boolean);
    if (!ids.length) return;
    const end = new Date();
    const start = new Date(end.getTime() - this._historyRange * 3600000);
    try {
      const result = await this._ws({
        type: "history/history_during_period",
        start_time: start.toISOString(),
        end_time: end.toISOString(),
        entity_ids: ids,
        minimal_response: true,
        no_attributes: true,
        significant_changes_only: false,
      });
      const byKey = {};
      for (const [key, entityId] of Object.entries(map)) {
        const rows = result[entityId] || [];
        byKey[key] = rows.map((row) => [((row.lu ?? row.lc) || 0) * 1000, row.s]);
      }
      this._history = { map, data: byKey, start: start.getTime(), end: end.getTime() };
    } catch (err) {
      this._history = { error: err.message || String(err) };
    }
    this._render();
  }

  /* ------------------------------------------------------------ events */

  async _onClick(event) {
    const el = event.target.closest("[data-action]");
    if (!el) return;
    const action = el.dataset.action;
    if (action === "tab") {
      this._tab = el.dataset.tab;
      this._message = null;
      if (this._tab === "overview") { await this._loadState(); this._loadHistory(); }
      if (this._tab === "params" || this._tab === "simulate") await this._loadParams();
      if (this._tab === "learning" || this._tab === "schedule") await this._loadLearning();
      if (this._tab === "log") await this._loadChangelog();
      if (this._tab === "export") { this._expInit(); this._render(); await this._loadExportSeries(); return; }
      this._render();
    } else if (action.startsWith("exp-")) {
      await this._onExportAction(action, el);
    } else if (action === "refresh") {
      await this._loadState();
      this._loadHistory();
    } else if (action === "range") {
      this._historyRange = Number(el.dataset.hours);
      this._render();
      this._loadHistory();
    } else if (action === "reset-param") {
      const meta = this._params.params.find((p) => p.key === el.dataset.key);
      this._draft[meta.key] = meta.default;
      this._render();
    } else if (action === "discard") {
      this._draft = {};
      this._render();
    } else if (action === "save") {
      await this._saveParams();
    } else if (action === "reset-all") {
      for (const meta of this._params.params) this._draft[meta.key] = meta.default;
      this._render();
    } else if (action === "simulate-draft") {
      this._tab = "simulate";
      this._render();
    } else if (action === "run-sim") {
      await this._runSimulation();
    } else if (action === "sim-hours") {
      this._simHours = Number(el.dataset.hours);
      this._render();
    } else if (action === "reset-learning") {
      if (!confirm(this.t("confirmReset"))) return;
      const msg = { type: "heat_conductor/learning/reset" };
      if (el.dataset.room) msg.room_id = el.dataset.room;
      await this._ws(msg);
      await this._loadLearning();
    }
  }

  _onChange(event) {
    const el = event.target;
    if (el.dataset && el.dataset.exp) { this._onExportChange(el); return; }
    if (!el.dataset || !el.dataset.param) return;
    const meta = this._params.params.find((p) => p.key === el.dataset.param);
    let value = meta.boolean ? el.checked : Number(el.value);
    if (!meta.boolean && !Number.isFinite(value)) return;
    if (value === meta.value) delete this._draft[meta.key];
    else this._draft[meta.key] = value;
    this._render();
  }

  async _saveParams() {
    const values = {};
    for (const [key, value] of Object.entries(this._draft)) {
      const meta = this._params.params.find((p) => p.key === key);
      if (meta && value !== meta.value) values[key] = value;
    }
    if (!Object.keys(values).length) return;
    this._busy = true;
    this._render();
    try {
      await this._ws({ type: "heat_conductor/params/set", values });
      this._draft = {};
      this._message = this.t("saved");
      await this._loadParams();
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._busy = false;
    this._render();
  }

  async _runSimulation() {
    this._busy = true;
    this._simulation = null;
    this._render();
    try {
      this._simulation = await this._ws({ type: "heat_conductor/simulate", values: this._draft, hours: this._simHours });
      this._error = null;
    } catch (err) {
      this._error = err.message || String(err);
    }
    this._busy = false;
    this._render();
  }

  /* ------------------------------------------------------------ render */

  _render() {
    CHART_REGISTRY.clear();
    const tabs = ["overview", "params", "learning", "schedule", "simulate", "log"];
    if (this.isAdmin) tabs.push("export");
    else if (this._tab === "export") this._tab = "overview";
    let body = "";
    if (!this._state && !this._error) body = `<div class="card">${this.t("loading")}</div>`;
    else if (this._tab === "overview") body = this._renderOverview();
    else if (this._tab === "params") body = this._renderParams();
    else if (this._tab === "learning") body = this._renderLearning();
    else if (this._tab === "schedule") body = this._renderSchedule();
    else if (this._tab === "simulate") body = this._renderSimulate();
    else if (this._tab === "log") body = this._renderLog();
    else if (this._tab === "export") body = this._renderExport();

    this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <div class="header">
        <ha-menu-button></ha-menu-button>
        <div class="title">${this.t("title")}</div>
        <div class="tabs">${tabs.map((tab) => `<button class="tab ${tab === this._tab ? "active" : ""}" data-action="tab" data-tab="${tab}">${this.t(`tabs.${tab}`)}</button>`).join("")}</div>
      </div>
      <div class="content">
        ${this._error ? `<div class="card error">${this.t("error")}: ${esc(this._error)}</div>` : ""}
        ${this._message ? `<div class="card ok">${esc(this._message)}</div>` : ""}
        ${body}
      </div>`;
    const menu = this.shadowRoot.querySelector("ha-menu-button");
    if (menu && this._hass) { menu.hass = this._hass; menu.narrow = this._narrow; }
    for (const chart of this.shadowRoot.querySelectorAll(".chart.hover")) {
      chart.addEventListener("pointermove", (e) => this._hoverChart(chart, e));
      chart.addEventListener("pointerleave", () => this._hideTip(chart));
    }
  }

  _hoverChart(chart, event) {
    const data = CHART_REGISTRY.get(chart.dataset.chart);
    const svg = chart.querySelector("svg");
    if (!data || !svg) return;
    const rect = svg.getBoundingClientRect();
    if (!rect.width) return;
    const x = ((event.clientX - rect.left) / rect.width) * data.width;
    const plotW = data.width - data.pad.l - data.pad.r;
    const frac = (x - data.pad.l) / plotW;
    if (frac < 0 || frac > 1) { this._hideTip(chart); return; }
    const t = data.x0 + frac * (data.x1 - data.x0);
    const cursor = svg.querySelector(".cursor");
    cursor.setAttribute("x1", x);
    cursor.setAttribute("x2", x);
    cursor.setAttribute("visibility", "visible");

    const date = new Date(t);
    const long = data.x1 - data.x0 > 86400000;
    const when = long
      ? date.toLocaleString(data.lang, { weekday: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })
      : date.toLocaleTimeString(data.lang, { hour: "2-digit", minute: "2-digit" });
    const rows = data.series.map((s) => {
      const v = valueAt(s.points, t, !!s.step);
      const text = s.format ? s.format(v) : v === null || !Number.isFinite(v) ? "–" : fmt(v, s.digits ?? 1, data.yUnit);
      return `<div class="tip-row"><i style="background:${s.color}"></i><span>${esc(s.name)}</span><b>${esc(text)}</b></div>`;
    }).join("");
    const tip = chart.querySelector(".tip");
    tip.innerHTML = `<div class="tip-time">${esc(when)}</div>${rows}`;
    tip.hidden = false;
    const box = chart.getBoundingClientRect();
    const left = event.clientX - box.left;
    const flip = left > box.width / 2;
    tip.style.left = flip ? "" : `${left + 12}px`;
    tip.style.right = flip ? `${box.width - left + 12}px` : "";
    tip.style.top = `${Math.max(0, event.clientY - box.top - 20)}px`;
  }

  _hideTip(chart) {
    const tip = chart.querySelector(".tip");
    if (tip) tip.hidden = true;
    const cursor = chart.querySelector(".cursor");
    if (cursor) cursor.setAttribute("visibility", "hidden");
  }

  _renderOverview() {
    const s = this._state;
    if (!s) return "";
    if (!s.loaded) return `<div class="card">${this.t("notLoaded")}</div>`;
    const lang = this.lang;
    const d = s.decision;
    const p = s.params;
    const demand = s.demand.total === null ? null : s.demand.total * 100;

    const machine = this._renderStateMachine(d.state);
    const gauge = `
      <div class="gauge">
        <div class="gauge-fill" style="width:${Math.min(demand ?? 0, 100)}%"></div>
        <div class="gauge-mark start" style="left:${p.start_threshold}%" title="${this.t("startThreshold")}"></div>
        <div class="gauge-mark stop" style="left:${p.stop_threshold}%" title="${this.t("stopThreshold")}"></div>
      </div>
      <div class="gauge-legend"><span>${this.t("totalDemand")}: <b>${fmt(demand, 0, "%")}</b></span>
      <span class="start">▲ ${this.t("startThreshold")} ${p.start_threshold} %</span>
      <span class="stop">▲ ${this.t("stopThreshold")} ${p.stop_threshold} %</span></div>`;

    const remaining = d.remaining_seconds;
    const timer = (label, active, totalMin) => {
      const pct = active && remaining !== null && totalMin > 0 ? Math.max(0, Math.min(100, 100 - (remaining / 60 / totalMin) * 100)) : 0;
      return `<div class="timer ${active ? "active" : ""}"><span>${label}</span><div class="bar-bg"><div class="bar-fg" style="width:${pct}%"></div></div><span>${active && remaining !== null ? `${fmt(remaining / 60, 0)} ${this.t("minutes")} ${this.t("remaining")}` : ""}</span></div>`;
    };
    const timers = `
      ${timer(this.t("confirm"), d.reason === "waiting_confirmation", p.start_confirm)}
      ${timer(this.t("minRun"), d.reason === "min_runtime", p.min_run)}
      ${timer(this.t("minPause"), d.reason === "waiting_min_pause", p.min_pause)}
      <div class="timer"><span>${this.t("startsHour")}</span><div class="bar-bg"><div class="bar-fg warn" style="width:${Math.min(100, (d.starts_last_hour / p.max_starts_per_hour) * 100)}%"></div></div><span>${d.starts_last_hour} / ${p.max_starts_per_hour}</span></div>
      ${d.request_heat && s.boiler && s.boiler.burner_active !== null ? `<div class="timer"><span>${this.t("burnerStartsRelease")}</span><div></div><span>${d.release_burner_starts ?? 0}</span></div>` : ""}`;

    const e = s.energy;
    const facts = [
      [this.t("outdoor"), `${fmt(s.outdoor.value, 1, "°C")} (${this.t("smoothed")} ${fmt(s.outdoor.smoothed, 1, "°C")})`],
      [this.t("forecast"), fmt(s.outdoor.forecast_12h, 1, "°C")],
      [this.t("flow") + " / " + this.t("return"), `${fmt(s.boiler.flow_temperature, 1)} / ${fmt(s.boiler.return_temperature, 1, "°C")}`],
      [this.t("burner"), s.boiler.burner_active === null ? this.t("unknown") : s.boiler.burner_active ? this.t("on") : this.t("off")],
      [this.t("energyToday"), e.has_gas_source ? fmt(e.gas_energy_today, 1, "kWh") : "–"],
      [this.t("power") + " / " + this.t("modulation"), e.has_gas_source ? `${fmt(e.burner_power, 1, "kW")} / ${fmt(e.burner_modulation, 0, "%")}` : "–"],
      [this.t("observation"), s.settings.observation_mode ? this.t("on") : this.t("off")],
      [this.t("roomControl"), s.settings.room_control_enabled ? this.t("on") : this.t("off")],
      ...(s.vacation && s.vacation.active
        ? [[this.t("vacationState"), s.vacation.automatic ? this.t("vacationAuto") : this.t("vacationScheduled")]]
        : []),
      ...this._boilerFeedbackFacts(s),
    ].map(([k, v]) => `<div class="fact"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("");

    const showUsage = s.rooms.some((r) => r.usage_entities > 0);
    const usageCell = (r) => {
      if (!showUsage) return "";
      if (!r.usage_entities || r.usage_enabled === false || r.in_use === null || r.in_use === undefined) return "<td>–</td>";
      return `<td>${r.in_use ? this.t("used") : this.t("unused")}</td>`;
    };
    const showShutters = s.rooms.some((r) => r.covers > 0);
    const shutterCell = (r) => {
      if (!showShutters) return "";
      if (!r.shutter) return "<td>–</td>";
      const txt = SHUTTER_TEXT[lang];
      const quiet = r.shutter.quiet_until ? `<div class="muted">${this.t("shutterQuiet")} ${esc(new Date(r.shutter.quiet_until).toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" }))}</div>` : "";
      return `<td>${esc(this.t("shutter"))}: <b>${esc(txt.wish[r.shutter.wish] || r.shutter.wish)}</b> (${esc(txt.reason[r.shutter.reason] || r.shutter.reason)})${quiet}</td>`;
    };
    const net = s.network;
    const plans = new Map((net ? net.rooms : []).map((p) => [p.room_id, p]));
    const coHeatCell = (r) => {
      if (!net) return "";
      const plan = plans.get(r.room_id);
      if (!plan) return "<td>–</td>";
      if (r.co_heat_enabled === false) return `<td class="muted">${this.t("coHeatOff")}</td>`;
      const need = plan.need_in === null ? "" : `<div class="muted">${this.t("needIn")} ${plan.need_in === 0 ? this.t("needNow") : this._duration(plan.need_in)}</div>`;
      if (!plan.active) return `<td>–${need}</td>`;
      const preview = net.executing ? "" : ` (${this.t("coHeatPreview")})`;
      return `<td><b>${this.t("coHeatUntil")} ${fmt(plan.goal, 1, "°C")}</b>${esc(preview)}<div class="muted">${esc(this.t("coHeatReasons")[plan.reason] || plan.reason)}</div>${need}</td>`;
    };
    const rows = s.rooms.map((r) => `
      <tr class="${r.status}">
        <td>${esc(r.name)}</td>
        <td>${fmt(r.temperature, 1)}</td>
        <td>${fmt(r.target, 1)}</td>
        <td>${r.setpoint ? esc(SOURCE_TEXT[lang][r.setpoint.source] || r.setpoint.source) : "–"}</td>
        <td>${r.valve === null ? "–" : fmt(r.valve * 100, 0, "%")}</td>
        <td>${fmt(r.deficit, 1, "K")}</td>
        <td><div class="mini"><div style="width:${Math.min(100, (r.demand ?? 0) * 100)}%"></div></div>${r.demand === null ? "–" : fmt(r.demand * 100, 0, "%")}</td>
        <td>${fmt(r.weight, 1)}</td>
        ${usageCell(r)}
        ${coHeatCell(r)}
        ${shutterCell(r)}
        <td>${esc(ROOM_STATUS_TEXT[lang][r.status] || r.status || "–")}${(r.problems || []).map((k) => `<div class="muted">${esc(ROOM_PROBLEM_TEXT[lang][k] || k)}</div>`).join("")}</td>
      </tr>`).join("");

    return `
      <div class="grid2">
        <div class="card">
          <div class="card-head"><h2>${this.t("boiler")}</h2><button data-action="refresh">${this.t("refresh")}</button></div>
          ${machine}
          <div class="reason">${this.t("reason")}: <b>${esc(REASON_TEXT[lang][d.reason] || d.reason)}${d.holding_rooms && d.holding_rooms.length ? ` (${esc(d.holding_rooms.join(", "))})` : ""}</b> · ${this.t("requestHeat")}: <b>${d.request_heat ? this.t("yes") : this.t("no")}</b></div>
          ${this._boilerWarnings(s)}
          ${gauge}
        </div>
        <div class="card">
          <h2>${this.t("timers")}</h2>
          ${timers}
          <div class="facts">${facts}</div>
        </div>
      </div>
      ${this._renderNetwork(s)}
      <div class="card">
        <h2>${this.t("rooms")}</h2>
        <div class="scroll"><table>
          <thead><tr><th>${this.t("room")}</th><th>${this.t("temp")}</th><th>${this.t("target")}</th><th>${this.t("source")}</th><th>${this.t("valve")}</th><th>${this.t("deficit")}</th><th>${this.t("demand")}</th><th>${this.t("weight")}</th>${showUsage ? `<th>${this.t("inUse")}</th>` : ""}${net ? `<th>${this.t("coHeat")}</th>` : ""}${showShutters ? `<th>${this.t("shutter")}</th>` : ""}<th>${this.t("status")}</th></tr></thead>
          <tbody>${rows}</tbody>
        </table></div>
      </div>
      ${this._renderHistory()}`;
  }

  _duration(minutes) {
    if (minutes === null || minutes === undefined) return "–";
    if (minutes < 60) return `${Math.round(minutes)} min`;
    const h = Math.floor(minutes / 60);
    const m = Math.round(minutes % 60);
    return m ? `${h} h ${m} min` : `${h} h`;
  }

  _renderNetwork(s) {
    const net = s.network;
    if (!net) return "";
    const names = new Map(s.rooms.map((r) => [r.room_id, r.name]));
    const name = (id) => names.get(id) || id;
    const active = net.rooms.filter((p) => p.active).map((p) => `${name(p.room_id)} (${this.t("coHeatUntil")} ${fmt(p.goal, 1, "°C")})`);
    const status = net.executing ? this.t("networkStates").active : this.t("networkStates")[net.blocked] || net.blocked;
    const nextAt = net.next_need_at ? new Date(net.next_need_at) : null;
    const facts = [
      [this.t("networkState"), status],
      [this.t("networkPhase"), this.t("phases")[net.phase] || net.phase],
      [this.t("heatingSurface"), `${fmt(net.sink, 1)} / ${this.t("heatingSurfaceNeeded")} ${fmt(net.sink_needed, 1)} ${this.t("radiatorsUnit")} (${net.sink_learned ? this.t("learnedTag") : this.t("startValue")})`],
      [net.executing ? this.t("coHeatedNow") : this.t("wouldCoHeat"), active.length ? active.join(", ") : this.t("none")],
      [this.t("nextNeed"), nextAt ? `${name(net.next_need_room)} · ${nextAt.toLocaleTimeString(this.lang, { hour: "2-digit", minute: "2-digit" })}` : "–"],
      ...(net.bundle_room ? [[this.t("bundling"), name(net.bundle_room)]] : []),
    ].map(([k, v]) => `<div class="fact"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("");
    return `<div class="card"><h2>${this.t("network")}</h2><p class="hint">${esc(this.t("networkIntro"))}</p><div class="facts">${facts}</div></div>`;
  }

  _boilerWarnings(s) {
    const d = s.boiler && s.boiler.diagnosis;
    if (!d) return "";
    const lines = [];
    if (d.relay_mismatch) lines.push(this.t("relayMismatch"));
    if (d.summer_mode_conflict) lines.push(this.t("summerConflict"));
    if (d.flow_sensor_suspect) lines.push(this.t("flowSuspect"));
    if (d.not_heating) lines.push(this.t("notHeating"));
    if (d.burner_locked && d.burner_lock_minutes) lines.push(`${this.t("burnerLock")}: ${fmt(d.burner_lock_minutes, 0, "min")}`);
    return lines.map((l) => `<div class="hint warn">${esc(l)}</div>`).join("");
  }

  _boilerFeedbackFacts(s) {
    const b = s.boiler || {};
    const d = b.diagnosis;
    const has = b.feedback_configured || {};
    if (!d) return [];
    const yesNo = (v) => (v === null || v === undefined ? "–" : v ? this.t("yes") : this.t("no"));
    const facts = [];
    if (has.relay_feedback) facts.push([this.t("boilerSees"), yesNo(d.relay_feedback)]);
    if (has.burner_lock) facts.push([this.t("burnerLock"), d.burner_lock_minutes === null ? "–" : fmt(d.burner_lock_minutes, 0, "min")]);
    if (has.winter_mode) facts.push([this.t("boilerSeason"), d.winter_mode === null ? "–" : d.winter_mode ? this.t("winter") : this.t("summer")]);
    if (has.pump) facts.push([this.t("boilerPump"), d.pump_on === null ? "–" : d.pump_on ? this.t("on") : this.t("off")]);
    if (has.boiler_flow) {
      const typical = d.flow_deviation_typical === null ? "" : ` (${this.t("typical")} ${fmt(d.flow_deviation_typical, 1, "K")})`;
      facts.push([this.t("boilerFlow"), `${fmt(d.boiler_flow, 1)} / ${fmt(b.flow_temperature, 1, "°C")}${typical}`]);
      facts.push([this.t("boilerSpread"), fmt(d.boiler_spread, 1, "K")]);
    }
    return facts;
  }

  _renderStateMachine(active) {
    const states = [
      ["off", 20, 20], ["heating", 250, 20], ["summer", 20, 90], ["frost_protection", 250, 90],
      ["manual", 480, 20], ["failsafe", 480, 90], ["disabled", 480, 160], ["starting", 20, 160],
    ];
    const lang = this.lang;
    const boxes = states.map(([key, x, y]) =>
      `<g class="state ${key === active ? "active" : ""}"><rect x="${x}" y="${y}" width="200" height="48" rx="10"/><text x="${x + 100}" y="${y + 29}" text-anchor="middle">${esc(STATE_TEXT[lang][key])}</text></g>`).join("");
    return `<svg class="machine" viewBox="0 0 700 220">
      <defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="arrow"/></marker></defs>
      <path d="M220,36 H250" class="edge" marker-end="url(#arr)"/>
      <path d="M250,52 H220" class="edge" marker-end="url(#arr)"/>
      ${boxes}
    </svg>`;
  }

  _renderHistory() {
    const h = this._history;
    const range = `<div class="range"><button class="${this._historyRange === 24 ? "active" : ""}" data-action="range" data-hours="24">${this.t("h24")}</button><button class="${this._historyRange === 168 ? "active" : ""}" data-action="range" data-hours="168">${this.t("d7")}</button></div>`;
    if (!h) return `<div class="card"><div class="card-head"><h2>${this.t("history")}</h2>${range}</div>${this.t("loading")}</div>`;
    if (h.error) return `<div class="card"><div class="card-head"><h2>${this.t("history")}</h2>${range}</div>${esc(h.error)}</div>`;
    const raw = (rows) => rows.map(([t, v]) => [t, v === "unavailable" || v === "unknown" || v === "" ? null : Number(v)]);
    // Sensors as 5-minute means, switching signals exactly as they happened.
    const num = (rows) => aggregate(raw(rows), h.start, h.end);
    const bool = (rows) => rows.map(([t, v]) => [t, v === "on" ? 1 : v === "off" ? 0 : null]);
    const onOff = (v) => (v === null ? "–" : v > 0 ? this.t("on") : this.t("off"));
    const p = this._state.params;
    const charts = [];
    if (h.data.total_demand?.length) {
      charts.push(timeChart({
        series: [{ name: this.t("totalDemand"), points: num(h.data.total_demand), area: true, digits: 0 }],
        thresholds: [
          { value: p.start_threshold, label: this.t("startThreshold"), color: "#e53935" },
          { value: p.stop_threshold, label: this.t("stopThreshold"), color: "#43a047" },
        ],
        yMin: 0, yMax: 100, yUnit: "%", lang: this.lang,
      }));
    }
    const binary = [];
    if (h.data.heat_request?.length) binary.push({ name: this.t("requestHeat"), points: bool(h.data.heat_request), step: true, color: "#ff5722", format: onOff });
    if (h.data.burner_active?.length) binary.push({ name: this.t("burner"), points: bool(h.data.burner_active).map(([t, v]) => [t, v === null ? null : v * 0.8]), step: true, color: "#1e88e5", format: onOff });
    if (binary.length) charts.push(timeChart({ series: binary, height: 90, yMin: 0, yMax: 1.1, lang: this.lang, yLabels: false }));
    const temps = [];
    if (h.data.outdoor_temperature?.length) temps.push({ name: this.t("outdoor"), points: num(h.data.outdoor_temperature) });
    if (h.data.outdoor_temperature_smoothed?.length) temps.push({ name: `${this.t("outdoor")} (${this.t("smoothed")})`, points: num(h.data.outdoor_temperature_smoothed) });
    if (temps.length) charts.push(timeChart({ series: temps, thresholds: [{ value: p.heating_limit, label: PARAM_TEXT[this.lang].heating_limit[0], color: "#fb8c00" }], yUnit: "°C", lang: this.lang }));
    const boiler = [];
    if (h.data.flow_temperature?.length) boiler.push({ name: this.t("flow"), points: num(h.data.flow_temperature), color: "#e53935" });
    if (h.data.return_temperature?.length) boiler.push({ name: this.t("return"), points: num(h.data.return_temperature), color: "#1e88e5" });
    if (boiler.length) charts.push(timeChart({ series: boiler, yUnit: "°C", lang: this.lang }));
    const rooms = this._state.rooms.filter((r) => h.data[`room_${r.room_id}`]?.length)
      .map((r, i) => ({ name: r.name, points: num(h.data[`room_${r.room_id}`]), color: COLORS[i % COLORS.length] }));
    if (rooms.length) charts.push(timeChart({ series: rooms, yUnit: "°C", lang: this.lang }));
    const markers = (this._state.changelog_times || []).filter((t) => new Date(t).getTime() >= h.start);
    const note = markers.length ? `<div class="hint">${markers.length} × ${this.t("log")}</div>` : "";
    return `<div class="card"><div class="card-head"><h2>${this.t("history")}</h2>${range}</div>${charts.join("") || this.t("noHistory")}${note}</div>`;
  }

  _renderParams() {
    const data = this._params;
    if (!data) return `<div class="card">${this.t("loading")}</div>`;
    const lang = this.lang;
    const editable = data.can_edit;
    const changes = Object.keys(this._draft).length;
    const groups = data.groups.map((group) => {
      const items = data.params.filter((p) => p.group === group).map((meta) => {
        const [label, description, effect] = PARAM_TEXT[lang][meta.key] || [meta.key, "", null];
        const value = meta.key in this._draft ? this._draft[meta.key] : meta.value;
        const changed = meta.key in this._draft;
        const input = meta.boolean
          ? `<label class="switch"><input type="checkbox" data-param="${meta.key}" ${value ? "checked" : ""} ${editable ? "" : "disabled"}><span></span></label>`
          : `<input type="number" data-param="${meta.key}" value="${esc(value)}" min="${meta.min}" max="${meta.max}" step="${meta.step === "any" ? "any" : meta.step}" ${editable ? "" : "disabled"}><span class="unit">${esc(meta.unit || "")}</span>`;
        const def = meta.boolean ? (meta.default ? this.t("on") : this.t("off")) : `${meta.default}${meta.unit ? " " + meta.unit : ""}`;
        const range = meta.boolean ? "" : ` · ${meta.min}–${meta.max}`;
        return `<div class="param ${changed ? "changed" : ""}">
          <div class="param-main">
            <div class="param-label">${esc(label)}</div>
            <div class="param-desc">${esc(description)}</div>
            ${effect ? `<div class="param-effect">${this.t("higher")}: ${esc(effect)}</div>` : ""}
            <div class="param-meta">${this.t("default")}: ${esc(def)}${esc(range)}</div>
          </div>
          <div class="param-input">${input}${editable && value !== meta.default ? `<button class="link" data-action="reset-param" data-key="${meta.key}">${this.t("resetDefault")}</button>` : ""}</div>
        </div>`;
      }).join("");
      return `<div class="card"><h2>${esc(this.t(`groups.${group}`))}</h2>${items}</div>`;
    }).join("");
    const bar = `<div class="savebar">
      ${editable ? "" : `<span class="hint">${this.t("readOnly")}</span>`}
      <span>${changes} ${this.t("changed")}</span>
      <button data-action="simulate-draft" ${changes ? "" : "disabled"}>${this.t("simulateDraft")}</button>
      ${editable ? `<button data-action="reset-all">${this.t("resetAll")}</button>
      <button data-action="discard" ${changes ? "" : "disabled"}>${this.t("discard")}</button>
      <button class="primary" data-action="save" ${changes && !this._busy ? "" : "disabled"}>${this.t("save")}</button>` : ""}
    </div>`;
    return `${bar}${this._renderIllustration()}${groups}`;
  }

  _renderIllustration() {
    const p = this._params.params.reduce((acc, m) => ({ ...acc, [m.key]: m.key in this._draft ? this._draft[m.key] : m.value }), {});
    const w = 900, h = 170, x0 = 40, x1 = w - 20, y = (v) => 20 + (1 - v / 100) * 110;
    const curve = [5, 12, 30, 48, 55, 40, 22, 12, 8, 6, 15, 35];
    const step = (x1 - x0) / (curve.length - 1);
    const path = curve.map((v, i) => `${i ? "L" : "M"}${x0 + i * step},${y(v)}`).join("");
    return `<div class="card"><h2>${esc(this.t("groups.start_stop"))} · ${esc(this.t("groups.cycle_protection"))}</h2>
      <svg class="illu" viewBox="0 0 ${w} ${h}">
        <path d="${path}" class="illu-curve"/>
        <line x1="${x0}" x2="${x1}" y1="${y(p.start_threshold)}" y2="${y(p.start_threshold)}" class="illu-start"/>
        <text x="${x1}" y="${y(p.start_threshold) - 5}" text-anchor="end" class="axis">${esc(this.t("startThreshold"))} ${p.start_threshold} %</text>
        <line x1="${x0}" x2="${x1}" y1="${y(p.stop_threshold)}" y2="${y(p.stop_threshold)}" class="illu-stop"/>
        <text x="${x1}" y="${y(p.stop_threshold) + 14}" text-anchor="end" class="axis">${esc(this.t("stopThreshold"))} ${p.stop_threshold} %</text>
        <rect x="${x0 + step * 2}" y="140" width="${Math.min(p.start_confirm / 10, 1) * step}" height="10" class="illu-confirm"/>
        <rect x="${x0 + step * 2.6}" y="152" width="${Math.min(p.min_run / 20, 3) * step}" height="10" class="illu-run"/>
        <rect x="${x0 + step * 6}" y="152" width="${Math.min(p.min_pause / 20, 3) * step}" height="10" class="illu-pause"/>
        <text x="${x0}" y="148" class="axis">${esc(this.t("confirm"))}</text>
        <text x="${x0}" y="162" class="axis">${esc(this.t("minRun"))} / ${esc(this.t("minPause"))}</text>
      </svg></div>`;
  }

  _renderLearning() {
    const data = this._learning;
    if (!data) return `<div class="card">${this.t("loading")}</div>`;
    const lang = this.lang;
    const statRow = (label, stat, unit, digits) =>
      `<tr><td>${esc(label)}</td><td>${stat.count}</td><td>${stat.mean === null ? "–" : fmt(stat.mean, digits, unit)}</td><td>${stat.std === null ? "–" : fmt(stat.std, digits)}</td><td>${stat.usable ? "✓" : "–"}</td></tr>`;
    const rooms = data.rooms.map((room) => {
      const bands = Object.entries(room.heat_rate).map(([band, stat]) => statRow(this.t(`bands.${band}`), stat, "K/h", 2)).join("");
      const history = room.history.length
        ? timeChart({
            series: [{ name: this.t("heatRate"), points: room.history.map((d) => [new Date(d.day).getTime(), d.heat_rate]) }],
            height: 120, yUnit: "K/h", lang,
          })
        : "";
      return `<div class="card">
        <div class="card-head"><h2>${esc(room.name)}</h2>${data.can_edit ? `<button data-action="reset-learning" data-room="${esc(room.room_id)}">${this.t("resetRoom")}</button>` : ""}</div>
        <table><thead><tr><th>${this.t("band")}</th><th>${this.t("samples")}</th><th>${this.t("heatRate")}</th><th>${this.t("std")}</th><th></th></tr></thead><tbody>${bands}</tbody></table>
        <p class="hint">${this.t("usedFor")}: ${this.t("usedHeat")}</p>
        <table><tbody>
          ${statRow(this.t("coolingTau"), room.cooling_tau, "h", 1)}
          ${statRow(this.t("deadTime"), room.dead_time, "min", 0)}
          ${room.overshoot ? statRow(this.t("overshoot"), room.overshoot, "K", 2) : ""}
        </tbody></table>
        <p class="hint">${this.t("usedCool")} ${this.t("usedDead")} ${room.overshoot ? this.t("usedOvershoot") : ""}</p>
        <div class="grid2">
          ${scatterChart({ points: room.heat_points, xLabel: `${this.t("outdoor")} °C`, yLabel: `${this.t("heatPoints")} (K/h)` }) || `<div class="hint">${this.t("heatPoints")}: ${this.t("notEnough")}</div>`}
          ${scatterChart({ points: room.cool_points, xLabel: "ΔT K", yLabel: `${this.t("coolPoints")} (h)` }) || `<div class="hint">${this.t("coolPoints")}: ${this.t("notEnough")}</div>`}
        </div>
        ${history ? `<h3>${this.t("learnHistory")}</h3>${history}` : ""}
      </div>`;
    }).join("");
    const b = data.boiler;
    const labels = [...b.buckets.map((v, i) => `<${v}`), `≥${b.buckets[b.buckets.length - 1]}`].map((l) => `${l}`);
    const bandRows = (stats, unit) => Object.entries(stats).map(([band, stat]) => statRow(this.t(`bands.${band}`), stat, unit, 0)).join("");
    const c = data.heating_curve;
    const curve = c.slope !== null ? `<p>${this.t("slope")}: <b>${fmt(c.slope, 2)}</b> · ${this.t("flowAt0")}: <b>${fmt(c.flow_at_0, 1, "°C")}</b></p>` : `<p class="hint">${this.t("notEnough")}</p>`;
    return `
      <div class="card"><div class="card-head"><p>${this.t("learningIntro")}</p>${data.can_edit ? `<button data-action="reset-learning">${this.t("resetLearning")}</button>` : ""}</div></div>
      ${this._renderUnreachable(data.unreachable)}
      ${rooms}
      <div class="card"><h2>${this.t("boilerCycles")}</h2>
        <div class="grid2">
          ${barChart({ values: b.run_histogram, labels, title: `${this.t("runs")} (${this.t("minutes")})` })}
          ${barChart({ values: b.pause_histogram, labels, title: `${this.t("pauses")} (${this.t("minutes")})` })}
        </div>
        <div class="grid2">
          <table><thead><tr><th>${this.t("runs")}</th><th>${this.t("samples")}</th><th>${this.t("mean")}</th><th>${this.t("std")}</th><th></th></tr></thead><tbody>${bandRows(b.runs, "min")}</tbody></table>
          <table><thead><tr><th>${this.t("pauses")}</th><th>${this.t("samples")}</th><th>${this.t("mean")}</th><th>${this.t("std")}</th><th></th></tr></thead><tbody>${bandRows(b.pauses, "min")}</tbody></table>
        </div>
      </div>
      <div class="card"><h2>${this.t("heatingCurve")}</h2>${curve}
        ${scatterChart({
          points: c.points, xLabel: `${this.t("outdoor")} °C`, yLabel: `${this.t("flow")} °C`,
          line: c.slope !== null ? [c.slope, c.flow_at_0] : null,
          suggestion: data.curve_advice && data.curve_advice.suggested ? [data.curve_advice.suggested.slope, data.curve_advice.suggested.flow_at_0] : null,
        })}
        ${data.curve_advice && data.curve_advice.suggested ? `<div class="hint"><span class="legend-swatch" style="border-color:#e53935"></span>${this.t("curveLegendNow")}<span class="legend-swatch" style="border-color:#43a047;border-top-style:dashed"></span>${this.t("curveLegendSuggested")}</div>` : ""}
      </div>
      ${this._renderCurveAdvice(data.curve_advice)}
      ${this._renderNetworkLearning(data.network)}`;
  }

  _renderUnreachable(list) {
    if (!list || !list.length) return "";
    const rows = list.map((r) => `<tr><td>${esc(r.name)}</td><td>${r.short_share === null ? "–" : fmt(r.short_share * 100, 0, "%")}</td><td>${r.short_deficit === null ? "–" : fmt(r.short_deficit, 1, "K")}</td><td>${esc(r.advice)}</td></tr>`).join("");
    return `<div class="card"><h2>${this.t("unreachable")}</h2>
      <div class="scroll"><table><thead><tr><th>${this.t("room")}</th><th>${this.t("shortShare")}</th><th>${this.t("shortDeficit")}</th><th>${this.t("advice")}</th></tr></thead><tbody>${rows}</tbody></table></div>
      <p class="hint">${this.t("unreachableHint")}</p>
    </div>`;
  }

  _renderNetworkLearning(n) {
    if (!n) return "";
    const sink = n.sink;
    const facts = [
      [this.t("sinkNeeded").replace("{minutes}", fmt(sink.target_run, 0)), `${fmt(sink.needed, 1)} ${this.t("radiatorsUnit")} (${sink.learned ? this.t("learnedTag") : this.t("startValue")})`],
      [this.t("sinkContinuous"), sink.continuous === null ? "–" : `${fmt(sink.continuous, 1)} ${this.t("radiatorsUnit")}`],
      [this.t("samples"), String(sink.samples)],
    ].map(([k, v]) => `<div class="fact"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("");
    const chart = scatterChart({ points: sink.points, xLabel: this.t("radiatorsUnit"), yLabel: this.t("sinkPoints") }) || `<p class="hint">${this.t("notEnough")}</p>`;
    const days = [...(n.kpi.days || []).slice(-14), ...(n.kpi.today ? [{ ...n.kpi.today, today: true }] : [])];
    const meanRun = (d) => (d.burner_starts ? d.burner_minutes / d.burner_starts : null);
    const perDegree = (d) => (d.gas_kwh !== null && d.degree_days ? d.gas_kwh / d.degree_days : null);
    const rows = days.map((d) => `<tr>
        <td>${d.today ? this.t("kpiToday") : esc(new Date(d.day).toLocaleDateString(this.lang, { weekday: "short", day: "numeric", month: "numeric" }))}</td>
        <td>${d.network ? "✓" : "–"}</td>
        <td>${d.releases}</td>
        <td>${d.burner_starts}</td>
        <td>${fmt(meanRun(d), 1, "min")}</td>
        <td>${d.short_runs}</td>
        <td>${d.co_heats}</td>
        <td>${fmt(d.gas_kwh, 1, "kWh")}</td>
        <td>${fmt(perDegree(d), 2, "kWh")}</td>
      </tr>`).join("");
    const finished = (n.kpi.days || []);
    const avg = (list, fn) => {
      const values = list.map(fn).filter((v) => v !== null && Number.isFinite(v));
      return values.length ? values.reduce((a, b) => a + b, 0) / values.length : null;
    };
    const summary = [true, false].map((flag) => {
      const list = finished.filter((d) => d.network === flag);
      if (!list.length) return "";
      return `<tr class="muted"><td>${this.t("kpiAverage")} ${flag ? this.t("kpiWith") : this.t("kpiWithout")} (${list.length})</td><td></td>
        <td>${fmt(avg(list, (d) => d.releases), 1)}</td>
        <td>${fmt(avg(list, (d) => d.burner_starts), 1)}</td>
        <td>${fmt(avg(list, meanRun), 1, "min")}</td>
        <td>${fmt(avg(list, (d) => d.short_runs), 1)}</td>
        <td>${fmt(avg(list, (d) => d.co_heats), 1)}</td>
        <td>${fmt(avg(list, (d) => d.gas_kwh), 1, "kWh")}</td>
        <td>${fmt(avg(list, perDegree), 2, "kWh")}</td></tr>`;
    }).join("");
    const table = rows
      ? `<div class="scroll"><table><thead><tr><th>${this.t("kpiDay")}</th><th>${this.t("kpiNetwork")}</th><th>${this.t("kpiReleases")}</th><th>${this.t("kpiStarts")}</th><th>${this.t("kpiMeanRun")}</th><th>${this.t("kpiShort")}</th><th>${this.t("kpiCoHeats")}</th><th>${this.t("kpiGas")}</th><th>${this.t("kpiPerDegreeDay")}</th></tr></thead><tbody>${rows}${summary}</tbody></table></div>`
      : `<p class="hint">${this.t("notEnough")}</p>`;
    return `<div class="card"><h2>${this.t("sinkTitle")}</h2><p class="hint">${esc(this.t("sinkIntro"))}</p><div class="facts">${facts}</div>${chart}</div>
      <div class="card"><h2>${this.t("kpiTitle")}</h2>${table}</div>`;
  }

  _renderSchedule() {
    const data = this._learning;
    if (!data) return `<div class="card">${this.t("loading")}</div>`;
    const p = data.presence;
    const state = this._state && this._state.learned_schedule;
    const days = this.t("weekdays");
    const hhmm = (minutes) => `${String(Math.floor(minutes / 60)).padStart(2, "0")}:${String(minutes % 60).padStart(2, "0")}`;
    const windows = p.windows.map((day, i) => {
      const text = day.length
        ? day.map((w) => `${hhmm(w.start)}–${hhmm(w.end === 1440 ? 1439 : w.end)}`).join(", ")
        : `<span class="hint">${this.t("noWindows")}</span>`;
      return `<tr><td>${esc(days[i])}</td><td>${text}</td></tr>`;
    }).join("");
    const status = [
      [this.t("daysObserved"), `${p.days_observed} / ${p.min_days}`],
      [this.t("status"), p.ready ? this.t("scheduleReady") : this.t("scheduleNotReady")],
      [this.t("learnedScheduleState"), state ? (state.enabled ? this.t("on") : this.t("off")) : "–"],
      [this.t("learnedScheduleNow"), state && state.occupancy ? this.t("occupancyTexts")[state.occupancy] : "–"],
      [this.t("nextArrival"), state && state.next_arrival
        ? new Date(state.next_arrival).toLocaleString(this.lang, { weekday: "short", hour: "2-digit", minute: "2-digit" }) : "–"],
    ].map(([k, v]) => `<div class="fact"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("");
    return `
      <div class="card">
        <div class="card-head"><h2>${this.t("scheduleTitle")}</h2></div>
        <p>${this.t("scheduleIntro")}</p>
        <div class="facts">${status}</div>
      </div>
      <div class="card">
        <h2>${this.t("presenceHeat")}</h2>
        ${presenceChart({ grid: p.grid, slotMinutes: p.slot_minutes, days: this.t("weekdays") })}
      </div>
      <div class="card">
        <h2>${this.t("suggestion")}</h2>
        <table><tbody>${windows}</tbody></table>
      </div>
      ${this._renderNight(data.night, hhmm, days)}`;
  }

  _renderNight(night, hhmm, days) {
    if (!night) return "";
    const sleep = this._state && this._state.sleep;
    const window = sleep && sleep.window && sleep.window.start !== null && sleep.window.end !== null
      ? `${hhmm(sleep.window.start)}–${hhmm(sleep.window.end)}`
      : this.t("noWindow");
    const facts = [
      [this.t("nightState"), sleep ? (sleep.sleeping ? this.t("sleeping") : this.t("awake")) : "–"],
      [this.t("nightWindow"), window],
      [this.t("nightSource"), sleep ? (this.t("nightSources")[sleep.source] || sleep.source) : "–"],
      [this.t("nightSensor"), !sleep || sleep.sensor === null || sleep.sensor === undefined
        ? "–" : sleep.sensor ? this.t("inBed") : this.t("outOfBed")],
      [this.t("daysObserved"), `${night.days_observed} / ${night.min_days}`],
    ].map(([k, v]) => `<div class="fact"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("");
    const rows = night.windows.map((day, i) => {
      const text = day.length
        ? day.map((w) => `${hhmm(w.start)}–${hhmm(w.end === 1440 ? 1439 : w.end)}`).join(", ")
        : `<span class="hint">–</span>`;
      return `<tr><td>${esc(days[i])}</td><td>${text}</td></tr>`;
    }).join("");
    return `
      <div class="card">
        <div class="card-head"><h2>${this.t("nightTitle")}</h2></div>
        <p>${this.t("nightIntro")}</p>
        <div class="facts">${facts}</div>
      </div>
      <div class="card">
        <h2>${this.t("nightHeat")}</h2>
        ${presenceChart({ grid: night.grid, slotMinutes: night.slot_minutes, days })}
      </div>
      ${night.ready ? `<div class="card"><h2>${this.t("nightWindows")}</h2><table><tbody>${rows}</tbody></table></div>` : ""}`;
  }

  _renderCurveAdvice(a) {
    if (!a) return "";
    const pct = (v) => fmt(v * 100, 0, "%");
    const intro = this.t("curveIntro").replace("{valve}", pct(a.target_valve));
    const facts = [];
    if (a.curve_setting) {
      facts.push([this.t("curveSetting"), a.suggested_setting ? `${fmt(a.curve_setting, 2)} → ${this.t("curveSettingSuggested")} ${fmt(a.suggested_setting, 1)}` : fmt(a.curve_setting, 2)]);
    }
    if (a.shift !== null) facts.push([this.t("curveShift"), fmt(a.shift, 1, "K")]);
    if (a.current && a.suggested) {
      facts.push([this.t("curveAt0"), `${fmt(a.suggested.flow_at_0, 1, "°C")} ${this.t("curveSuggested")} · ${fmt(a.current.flow_at_0, 1, "°C")} ${this.t("curveNow")}`]);
    }
    const factRows = facts.map(([k, v]) => `<div class="fact"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join("");
    const rows = a.bands.map((b) => `<tr>
        <td>${fmt(b.from, 0)} … ${fmt(b.to, 0)} °C</td>
        <td>${b.samples}${b.samples < a.min_samples ? ` / ${a.min_samples}` : ""}</td>
        <td>${fmt(b.flow_setpoint, 1, "°C")}</td>
        <td>${b.bottleneck ? `${esc(b.bottleneck)} (${pct(b.bottleneck_share)})` : "–"}</td>
        <td>${pct(b.valve)}</td>
        <td>${pct(b.too_cold_share)}</td>
        <td>${b.recommended === null ? "–" : fmt(b.recommended, 1, "°C")}</td>
        <td>${b.change === null ? "–" : `${b.change > 0 ? "+" : ""}${fmt(b.change, 1, "K")}`}</td>
      </tr>`).join("");
    const table = a.bands.length
      ? `<div class="scroll"><table><thead><tr><th>${this.t("curveBand")}</th><th>${this.t("samples")}</th><th>${this.t("flow")}</th><th>${this.t("curveBottleneck")}</th><th>${this.t("curveValve")}</th><th>${this.t("curveTooCold")}</th><th>${this.t("curveRecommended")}</th><th>${this.t("curveChange")}</th></tr></thead><tbody>${rows}</tbody></table></div>`
      : "";
    return `<div class="card"><h2>${this.t("curveAdvice")}</h2>
      <p class="hint">${esc(intro)}</p>
      ${a.ready ? `<div class="facts">${factRows}</div>` : `<p>${esc(this.t("curveNotReady").replace("{samples}", a.min_samples))}</p>`}
      ${table}
      ${a.ready ? `<p class="hint">${esc(this.t("curveNote"))}</p>` : ""}
    </div>`;
  }

  _renderSimulate() {
    const lang = this.lang;
    const draftKeys = Object.keys(this._draft);
    const draftList = draftKeys.length
      ? `<ul>${draftKeys.map((k) => `<li>${esc((PARAM_TEXT[lang][k] || [k])[0])}: <b>${esc(this._draft[k])}</b></li>`).join("")}</ul>`
      : `<p class="hint">${this.t("noDraft")}</p>`;
    const hours = [24, 48, 168].map((hh) => `<button class="${this._simHours === hh ? "active" : ""}" data-action="sim-hours" data-hours="${hh}">${hh} h</button>`).join("");
    let result = "";
    const sim = this._simulation;
    if (this._busy) result = `<div class="card">${this.t("running")}</div>`;
    else if (sim) {
      const row = (label, a, b) => `<tr><td>${esc(label)}</td><td>${esc(a ?? "–")}</td><td>${esc(b ?? "–")}</td></tr>`;
      const toPoints = (series, key, scale = 1) => series.map((s) => [new Date(s.t).getTime(), s[key] === null ? null : s[key] * scale]);
      result = `<div class="card">
        <table><thead><tr><th></th><th>${this.t("current")}</th><th>${this.t("draft")}</th></tr></thead><tbody>
          ${row(this.t("starts"), sim.current.starts, sim.draft.starts)}
          ${row(this.t("runtime"), sim.current.runtime_minutes, sim.draft.runtime_minutes)}
          ${row(this.t("deficitShare"), fmt(sim.current.deficit_share, 1, "%"), fmt(sim.draft.deficit_share, 1, "%"))}
          ${row(`${this.t("realBurner")} – ${this.t("starts")}`, sim.current.real_burner_starts, "")}
          ${row(`${this.t("realBurner")} – ${this.t("runtime")}`, sim.current.real_burner_runtime_minutes, "")}
        </tbody></table>
        <h3>${this.t("simChart")}</h3>
        ${timeChart({ series: [{ name: `${this.t("totalDemand")}`, points: toPoints(sim.current.series, "demand"), area: true, step: true, color: "#9e9e9e" }], yMin: 0, yMax: 100, yUnit: "%", lang })}
        ${timeChart({
          series: [
            { name: `${this.t("requestHeat")} – ${this.t("current")}`, points: toPoints(sim.current.series, "request"), step: true, color: "#ff5722" },
            { name: `${this.t("requestHeat")} – ${this.t("draft")}`, points: toPoints(sim.draft.series, "request", 0.8), step: true, color: "#8e24aa" },
            { name: this.t("realBurner"), points: toPoints(sim.current.series, "burner", 0.6), step: true, color: "#1e88e5" },
          ],
          height: 110, yMin: 0, yMax: 1.1, lang,
        })}
      </div>`;
    }
    return `<div class="card"><p>${this.t("simIntro")}</p>
      <h3>${this.t("draft")}</h3>${draftList}
      <div class="range">${this.t("hours")}: ${hours}</div>
      <button class="primary" data-action="run-sim" ${this._busy ? "disabled" : ""}>${this.t("run")}</button></div>${result}`;
  }

  /* ------------------------------------------------------------ export */

  _expInit() {
    if (this._exp) return;
    const end = new Date();
    this._exp = {
      preset: "h24", start: this._toLocalInput(new Date(end.getTime() - 24 * 3600 * 1000)), end: this._toLocalInput(end),
      interval: "900", source: "auto", format: "csv",
      series: null, keepDays: null, selected: new Set(), loaded: false, loading: false, busy: null, error: null,
    };
  }

  _toLocalInput(d) {
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
  }

  async _loadExportSeries() {
    const x = this._exp;
    if (!x || x.loaded || x.loading) return;
    x.loading = true;
    try {
      const res = await this._ws({ type: "heat_conductor/export_series" });
      x.series = res.series || [];
      x.keepDays = res.keep_days ?? null;
      x.selected = new Set(x.series.map((s) => s.key));
      x.loaded = true;
      x.error = null;
    } catch (err) {
      x.error = err.message || String(err);
    }
    x.loading = false;
    this._render();
  }

  _onExportChange(el) {
    const x = this._exp;
    if (!x) return;
    const k = el.dataset.exp;
    // State is updated without re-rendering so typing/picking is not interrupted.
    if (k === "start" || k === "end") { x[k] = el.value; x.preset = null; }
    else if (k === "interval" || k === "source" || k === "format") {
      x[k] = el.value;
      if (k === "format") this._render();
    } else if (k === "series") {
      if (el.checked) x.selected.add(el.dataset.key); else x.selected.delete(el.dataset.key);
    }
  }

  async _onExportAction(action, el) {
    const x = this._exp;
    if (!x) return;
    if (action === "exp-preset") {
      const hours = { h24: 24, d7: 168, d30: 720, y1: 8760 }[el.dataset.preset];
      const end = new Date();
      x.preset = el.dataset.preset;
      x.start = this._toLocalInput(new Date(end.getTime() - hours * 3600 * 1000));
      x.end = this._toLocalInput(end);
      if (x.preset === "y1") x.source = "auto";
      this._render();
    } else if (action === "exp-group") {
      for (const s of x.series || []) {
        if (String(s.group) === el.dataset.group) {
          if (el.dataset.mode === "all") x.selected.add(s.key); else x.selected.delete(s.key);
        }
      }
      this._render();
    } else if (action === "exp-series") {
      await this._downloadExport("series");
    } else if (action === "exp-learning" || action === "exp-changelog" || action === "exp-daily") {
      await this._downloadExport(action.slice(4), el.dataset.format);
    }
  }

  async _downloadExport(dataset, format) {
    const x = this._exp;
    if (!x || x.busy) return;
    const params = new URLSearchParams();
    params.set("dataset", dataset);
    if (dataset === "series") {
      const start = new Date(x.start), end = new Date(x.end);
      if (!x.start || !x.end || Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || start >= end) {
        x.error = this.t("exp.badRange"); this._render(); return;
      }
      const keys = (x.series || []).map((s) => s.key).filter((key) => x.selected.has(key));
      if (!keys.length) { x.error = this.t("exp.pickSeries"); this._render(); return; }
      params.set("format", x.format);
      params.set("start", start.toISOString());
      params.set("end", end.toISOString());
      params.set("series", keys.join(","));
      params.set("interval", x.interval);
      params.set("source", x.source);
    } else if (dataset === "daily") {
      const start = new Date(x.start), end = new Date(x.end);
      if (!x.start || !x.end || Number.isNaN(start.getTime()) || Number.isNaN(end.getTime()) || start >= end) {
        x.error = this.t("exp.badRange"); this._render(); return;
      }
      params.set("format", format || "csv");
      params.set("start", start.toISOString());
      params.set("end", end.toISOString());
    } else {
      params.set("format", format || "csv");
    }
    const url = `/api/heat_conductor/export?${params.toString()}`;
    const fallbackName = `heat_conductor_${dataset}_${new Date().toISOString().slice(0, 10)}.${params.get("format")}`;
    x.busy = dataset === "series" ? "series" : `${dataset}:${params.get("format")}`;
    x.error = null;
    this._render();
    try {
      const resp = this._hass.fetchWithAuth
        ? await this._hass.fetchWithAuth(url)
        : await fetch(url, { headers: { Authorization: `Bearer ${this._hass.auth.data.access_token}` } });
      if (!resp.ok) {
        let text = "";
        try { text = (await resp.text()).trim(); } catch (e) { /* ignore */ }
        try { text = JSON.parse(text).message || text; } catch (e) { /* plain text */ }
        throw new Error(`${resp.status}${text ? `: ${text.slice(0, 300)}` : resp.statusText ? ` ${resp.statusText}` : ""}`);
      }
      const blob = await resp.blob();
      const name = this._filenameFrom(resp.headers.get("Content-Disposition")) || fallbackName;
      const href = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = href;
      a.download = name;
      a.style.display = "none";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(href), 1000);
    } catch (err) {
      x.error = `${this.t("exp.failed")}: ${err.message || err}`;
    }
    x.busy = null;
    this._render();
  }

  _filenameFrom(header) {
    if (!header) return null;
    const star = /filename\*\s*=\s*(?:UTF-8'[^']*')?([^;]+)/i.exec(header);
    if (star) { try { return decodeURIComponent(star[1].trim().replace(/^"|"$/g, "")); } catch (e) { /* fall through */ } }
    const plain = /filename\s*=\s*("([^"]+)"|[^;]+)/i.exec(header);
    return plain ? (plain[2] || plain[1]).trim() : null;
  }

  _renderExport() {
    const x = this._exp;
    if (!x) return "";
    const opt = (value, current, label) => `<option value="${esc(value)}" ${String(current) === String(value) ? "selected" : ""}>${esc(label)}</option>`;
    const presets = ["h24", "d7", "d30", "y1"].map((p) => `<button class="${x.preset === p ? "active" : ""}" data-action="exp-preset" data-preset="${p}">${this.t(`exp.${p}`)}</button>`).join("");
    let list = "";
    if (x.loading || !x.loaded) list = x.error && !x.loading ? "" : `<p class="hint">${this.t("loading")}</p>`;
    else if (!x.series.length) list = `<p class="hint">${this.t("exp.noSeries")}</p>`;
    else {
      const groups = new Map();
      for (const s of x.series) {
        const g = String(s.group);
        if (!groups.has(g)) groups.set(g, { name: g === "central" ? this.t("exp.central") : (s.group_name || g), items: [] });
        groups.get(g).items.push(s);
      }
      const order = [...groups.keys()].sort((a, b) => (a === "central" ? -1 : b === "central" ? 1 : 0));
      list = order.map((g) => {
        const grp = groups.get(g);
        const boxes = grp.items.map((s) => `<label class="exp-item"><input type="checkbox" data-exp="series" data-key="${esc(s.key)}" ${x.selected.has(s.key) ? "checked" : ""}> ${esc(s.name)}${s.unit ? ` <span class="muted">(${esc(s.unit)})</span>` : ""}</label>`).join("");
        return `<div class="exp-group"><div class="card-head"><h3>${esc(grp.name)}</h3><span><button class="link" data-action="exp-group" data-mode="all" data-group="${esc(g)}">${this.t("exp.all")}</button><button class="link" data-action="exp-group" data-mode="none" data-group="${esc(g)}">${this.t("exp.none")}</button></span></div><div class="exp-items">${boxes}</div></div>`;
      }).join("");
    }
    const retention = x.keepDays ? this.t("exp.retention").replace("{days}", esc(x.keepDays)) : this.t("exp.retentionUnknown");
    const seriesBusy = x.busy === "series";
    const moreBtn = (ds, label) => `<div class="exp-row"><b>${this.t(`exp.${label}`)}</b>${["csv", "json"].map((f) => `<button data-action="exp-${ds}" data-format="${f}" ${x.busy ? "disabled" : ""}>${x.busy === `${ds}:${f}` ? this.t("exp.downloading") : f.toUpperCase()}</button>`).join("")}</div>`;
    return `
      ${x.error ? `<div class="card error">${esc(x.error)}</div>` : ""}
      <div class="card">
        <div class="card-head"><h2>${this.t("exp.values")}</h2></div>
        <h3>${this.t("exp.range")}</h3>
        <div class="range">${presets}</div>
        <div class="exp-row">
          <label>${this.t("exp.from")} <input type="datetime-local" data-exp="start" value="${esc(x.start)}"></label>
          <label>${this.t("exp.to")} <input type="datetime-local" data-exp="end" value="${esc(x.end)}"></label>
        </div>
        <div class="exp-row">
          <label>${this.t("exp.format")} <select data-exp="format">${opt("csv", x.format, "CSV")}${opt("json", x.format, "JSON")}</select></label>
          <label>${this.t("exp.interval")} <select data-exp="interval" ${x.format === "json" ? "disabled" : ""}>${opt("300", x.interval, this.t("exp.m5"))}${opt("900", x.interval, this.t("exp.m15"))}${opt("3600", x.interval, this.t("exp.h1"))}</select></label>
          <label>${this.t("exp.source")} <select data-exp="source">${opt("auto", x.source, this.t("exp.auto"))}${opt("states", x.source, this.t("exp.states"))}${opt("statistics", x.source, this.t("exp.statistics"))}</select></label>
        </div>
        <p class="hint">${retention}${x.format === "json" ? ` ${this.t("exp.intervalCsvOnly")}` : ""}</p>
        <h3>${this.t("exp.series")}</h3>
        ${list}
        <button class="primary" data-action="exp-series" ${x.busy || !x.loaded ? "disabled" : ""}>${seriesBusy ? this.t("exp.downloading") : this.t("exp.download")}</button>
      </div>
      <div class="card">
        <div class="card-head"><h2>${this.t("exp.more")}</h2></div>
        ${moreBtn("learning", "learning")}
        ${moreBtn("changelog", "changelog")}
        ${moreBtn("daily", "daily")}
        <p class="hint">${this.t("exp.dailyHint")}</p>
      </div>`;
  }

  _renderLog() {
    const entries = this._changelog;
    if (!entries) return `<div class="card">${this.t("loading")}</div>`;
    if (!entries.length) return `<div class="card">${this.t("emptyLog")}</div>`;
    const lang = this.lang;
    const rows = entries.map((e) => `<tr><td>${esc(new Date(e.time).toLocaleString(lang))}</td><td>${esc(e.user ?? "–")}</td><td>${esc((PARAM_TEXT[lang][e.key] || [e.key])[0])}</td><td>${esc(e.old)}</td><td>${esc(e.new)}</td></tr>`).join("");
    return `<div class="card"><h2>${this.t("log")}</h2><div class="scroll"><table><thead><tr><th>${this.t("time")}</th><th>${this.t("user")}</th><th>${this.t("parameter")}</th><th>${this.t("oldValue")}</th><th>${this.t("newValue")}</th></tr></thead><tbody>${rows}</tbody></table></div></div>`;
  }
}

const STYLE = `
  :host { display:block; background: var(--primary-background-color, #fafafa); color: var(--primary-text-color, #212121); min-height: 100vh; font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
  .header { display:flex; align-items:center; flex-wrap:wrap; gap:8px; padding: 4px 12px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); position: sticky; top:0; z-index:2; }
  .title { font-size: 20px; margin-right: 16px; }
  .tabs { display:flex; flex-wrap:wrap; gap:4px; }
  .tab { background: transparent; border: none; color: inherit; padding: 12px 10px; cursor: pointer; font-size: 14px; opacity: .8; border-bottom: 2px solid transparent; }
  .tab.active { opacity: 1; border-bottom-color: currentColor; }
  .content { padding: 16px; max-width: 1400px; margin: 0 auto; box-sizing: border-box; }
  .card { background: var(--card-background-color, #fff); border-radius: var(--ha-card-border-radius, 12px); box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.15)); border: 1px solid var(--divider-color, transparent); padding: 16px; margin-bottom: 16px; }
  .card.error { border-color: var(--error-color, #db4437); color: var(--error-color, #db4437); }
  .card.ok { border-color: var(--success-color, #43a047); }
  .card-head { display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; }
  h2 { font-size: 18px; margin: 0 0 12px; font-weight: 500; }
  h3 { font-size: 15px; margin: 16px 0 8px; font-weight: 500; }
  button { background: var(--secondary-background-color, #eee); color: var(--primary-text-color); border: 1px solid var(--divider-color, #ccc); border-radius: 8px; padding: 6px 12px; cursor: pointer; font: inherit; }
  button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
  button:disabled { opacity: .5; cursor: default; }
  button.link { background:none; border:none; color: var(--primary-color); padding: 4px; }
  button.active { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .grid2 { display:grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 16px; }
  .grid2 > .card { margin-bottom: 0; }
  .machine { width:100%; max-height: 220px; }
  .machine .state rect { fill: var(--secondary-background-color, #eee); stroke: var(--divider-color, #bbb); }
  .machine .state text { fill: var(--primary-text-color); font-size: 15px; }
  .machine .state.active rect { fill: var(--primary-color); stroke: var(--primary-color); }
  .machine .state.active text { fill: var(--text-primary-color, #fff); font-weight: 600; }
  .machine .edge { stroke: var(--secondary-text-color); stroke-width: 2; fill:none; }
  .machine .arrow { fill: var(--secondary-text-color); }
  .reason { margin: 8px 0 16px; }
  .gauge { position:relative; height: 22px; background: var(--secondary-background-color, #eee); border-radius: 11px; overflow: visible; }
  .gauge-fill { height:100%; background: var(--primary-color); border-radius: 11px; }
  .gauge-mark { position:absolute; top:-4px; width:3px; height:30px; }
  .gauge-mark.start { background: #e53935; } .gauge-mark.stop { background: #43a047; }
  .gauge-legend { display:flex; flex-wrap:wrap; gap: 12px; margin-top: 8px; font-size: 13px; }
  .gauge-legend .start { color:#e53935; } .gauge-legend .stop { color:#43a047; }
  .timer { display:grid; grid-template-columns: 160px 1fr 120px; align-items:center; gap: 8px; margin-bottom: 8px; font-size: 13px; opacity: .6; }
  .timer.active { opacity: 1; font-weight: 500; }
  .bar-bg { background: var(--secondary-background-color, #eee); height: 10px; border-radius: 5px; overflow:hidden; }
  .bar-fg { background: var(--primary-color); height: 100%; }
  .bar-fg.warn { background: #fb8c00; }
  .facts { display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 6px 16px; margin-top: 16px; }
  .fact { display:flex; justify-content:space-between; gap: 8px; border-bottom: 1px solid var(--divider-color, #eee); padding: 4px 0; font-size: 13px; }
  .scroll { overflow-x:auto; }
  table { border-collapse: collapse; width: 100%; font-size: 13px; }
  th, td { text-align:left; padding: 6px 8px; border-bottom: 1px solid var(--divider-color, #eee); white-space: nowrap; }
  th { color: var(--secondary-text-color); font-weight: 500; }
  tr.stale td, tr.degraded td { color: var(--warning-color, #fb8c00); }
  tr.window_open td { color: var(--info-color, #039be5); }
  .mini { display:inline-block; width: 60px; height: 8px; background: var(--secondary-background-color, #eee); border-radius: 4px; margin-right: 6px; vertical-align: middle; overflow:hidden; }
  .mini div { height:100%; background: var(--primary-color); }
  .chart { margin: 8px 0 16px; position: relative; }
  .chart .cursor { stroke: var(--secondary-text-color); stroke-width: 1; stroke-dasharray: 3 3; }
  .tip { position: absolute; pointer-events: none; z-index: 2; min-width: 140px; padding: 6px 8px; border-radius: 6px;
    background: var(--card-background-color, #fff); color: var(--primary-text-color); font-size: 12px;
    box-shadow: 0 2px 8px rgba(0,0,0,.25); border: 1px solid var(--divider-color); }
  .tip-time { font-weight: 600; margin-bottom: 4px; }
  .tip-row { display: grid; grid-template-columns: 10px 1fr auto; gap: 6px; align-items: center; white-space: nowrap; }
  .tip-row i { width: 10px; height: 3px; display: inline-block; }
  .chart svg { width: 100%; height: auto; display:block; }
  .chart.small svg { max-height: 240px; }
  .chart-title { font-size: 13px; color: var(--secondary-text-color); margin-bottom: 4px; }
  .grid { stroke: var(--divider-color, #ddd); stroke-width: 1; }
  .axis { fill: var(--secondary-text-color, #777); font-size: 11px; }
  .dot { fill: var(--primary-color); opacity: .7; }
  .fit { stroke: #e53935; stroke-width: 2; }
  .bar { fill: var(--primary-color); opacity: .8; }
  .legends { display:flex; flex-wrap:wrap; gap: 12px; font-size: 12px; margin-top: 4px; }
  .legend i { display:inline-block; width: 12px; height: 3px; margin-right: 4px; vertical-align: middle; }
  .legend.unit { color: var(--secondary-text-color); }
  .range { display:flex; gap: 6px; align-items:center; margin: 8px 0; flex-wrap:wrap; }
  .hint { color: var(--secondary-text-color); font-size: 13px; }
  .muted { color: var(--secondary-text-color); font-size: 12px; font-weight: normal; }
  .fit.suggestion { stroke: #43a047; stroke-dasharray: 6 4; }
  .legend-swatch { display: inline-block; width: 18px; height: 0; border-top: 2px solid; vertical-align: middle; margin: 0 4px 0 10px; }
  .hint.warn { color: var(--error-color, #db4437); font-weight: 500; margin-top: 4px; }
  .savebar { position: sticky; top: 56px; z-index: 1; display:flex; flex-wrap:wrap; align-items:center; gap: 8px; justify-content:flex-end; background: var(--card-background-color, #fff); border: 1px solid var(--divider-color, #ddd); border-radius: 12px; padding: 8px 12px; margin-bottom: 16px; }
  .param { display:flex; justify-content:space-between; gap: 16px; padding: 12px 0; border-bottom: 1px solid var(--divider-color, #eee); flex-wrap: wrap; }
  .param:last-child { border-bottom: none; }
  .param.changed { background: linear-gradient(90deg, rgba(3,169,244,.08), transparent); }
  .param-main { flex: 1 1 380px; }
  .param-label { font-weight: 500; }
  .param-desc { font-size: 13px; margin-top: 2px; }
  .param-effect { font-size: 13px; margin-top: 2px; color: var(--secondary-text-color); }
  .param-meta { font-size: 12px; margin-top: 4px; color: var(--secondary-text-color); }
  .param-input { display:flex; align-items:center; gap: 6px; min-width: 250px; justify-content: flex-start; }
  .param-input input[type=number] { width: 100px; padding: 6px; border-radius: 6px; border: 1px solid var(--divider-color, #ccc); background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
  .unit { color: var(--secondary-text-color); font-size: 13px; min-width: 40px; }
  .switch { position: relative; display:inline-block; width: 40px; height: 22px; }
  .switch input { opacity: 0; width: 0; height: 0; }
  .switch span { position:absolute; inset:0; background: var(--divider-color, #ccc); border-radius: 11px; transition: .2s; }
  .switch span:before { content:""; position:absolute; width: 16px; height: 16px; left: 3px; top: 3px; background: #fff; border-radius: 50%; transition: .2s; }
  .switch input:checked + span { background: var(--primary-color); }
  .switch input:checked + span:before { transform: translateX(18px); }
  .illu { width: 100%; height: auto; }
  .illu-curve { fill:none; stroke: var(--primary-color); stroke-width: 3; }
  .illu-start { stroke:#e53935; stroke-dasharray: 6 4; } .illu-stop { stroke:#43a047; stroke-dasharray: 6 4; }
  .illu-confirm { fill:#fb8c00; } .illu-run { fill: var(--primary-color); } .illu-pause { fill:#9e9e9e; }
  .exp-row { display:flex; flex-wrap:wrap; align-items:center; gap: 12px; margin: 8px 0; }
  .exp-row label { display:flex; align-items:center; gap: 6px; font-size: 13px; }
  .exp-row input, .exp-row select { padding: 6px; border-radius: 6px; border: 1px solid var(--divider-color, #ccc); background: var(--card-background-color); color: var(--primary-text-color); font: inherit; }
  .exp-items { display:grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 4px 16px; }
  .exp-item { display:flex; align-items:center; gap: 6px; font-size: 13px; }
  .exp-group .card-head h3 { margin: 12px 0 4px; }
  @media (max-width: 600px) { .timer { grid-template-columns: 1fr; } .content { padding: 8px; } }
`;

customElements.define("heat-conductor-panel", HeatConductorPanel);
