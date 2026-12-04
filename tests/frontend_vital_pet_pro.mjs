import assert from "node:assert/strict";
import { test } from "node:test";

let Panel;
globalThis.HTMLElement = class {};
globalThis.customElements = { get: () => null, define: (_name, value) => { Panel = value; } };
await import("../custom_components/levoit_esphome/frontend/levoit-esphome-panel.js");

// a Vital Pet Pro page: controls key -> state
function petPro(states, model = "VITALPETPRO") {
  const panel = Object.create(Panel.prototype);
  const controls = {};
  const hass = { states: {} };
  for (const [key, [state, attributes = {}]] of Object.entries(states)) {
    const entityId = key.replace(/^text_sensor\./, "sensor.");
    controls[key] = entityId;
    hass.states[entityId] = { entity_id: entityId, state, attributes };
  }
  panel._page = { model, controls };
  panel._hass = hass;
  return panel;
}

test("the timer needs the purifier on: the ESP clears it while off", () => {
  const off = petPro({ "fan.fan": ["off"], "number.timer": ["0", { unit_of_measurement: "min" }] })._timerSection();
  assert.match(off, /Turn the purifier on to set one/);
  assert.match(off, /<button class="opt" disabled/);
  const on = petPro({ "fan.fan": ["on"], "number.timer": ["0", { unit_of_measurement: "min" }] })._timerSection();
  assert.match(on, /Pick a time to turn the purifier off/);
  assert.doesNotMatch(on, /<button class="opt" disabled/);
});

test("other purifiers set a timer while off, as before", () => {
  const core = petPro({ "fan.fan": ["off"], "number.timer": ["0", { unit_of_measurement: "min" }] }, "CORE300S");
  assert.doesNotMatch(core._timerSection(), /disabled/);
});

test("self clean: start, running with its time left, paused", () => {
  const idle = petPro({ "switch.self_clean": ["off"], "sensor.self_clean_remaining": ["0", { unit_of_measurement: "s" }] });
  const idleHtml = idle._selfCleanSection();
  assert.match(idleHtml, /Self clean/);
  assert.match(idleHtml, /Cleans the pre-filter for 12 minutes/);
  assert.doesNotMatch(idleHtml, /Time left/);

  const running = petPro({
    "switch.self_clean": ["on"],
    "sensor.self_clean_remaining": ["541", { unit_of_measurement: "s" }],
  })._selfCleanSection();
  assert.match(running, /off pauses it/);
  assert.match(running, /10 min/);

  const paused = petPro({
    "switch.self_clean": ["off"],
    "binary_sensor.self_clean_paused": ["on"],
    "sensor.self_clean_remaining": ["300", { unit_of_measurement: "s" }],
  })._selfCleanSection();
  assert.match(paused, /Paused; on resumes it/);
  assert.match(paused, /5 min/);
});

test("no self clean switch, no section", () => {
  assert.equal(petPro({ "switch.display": ["on"] }, "VITAL200S")._selfCleanSection(), "");
});

test("TVOC shows with its level word", () => {
  const hero = petPro({
    "sensor.pm25": ["3", { unit_of_measurement: "µg/m³" }],
    "sensor.tvoc": ["120"],
    "sensor.tvoc_level": ["2"],
  })._hero();
  assert.match(hero, /<div class="t-label">TVOC<\/div><div class="t-val">120<span class="aqi-badge q2">Good<\/span>/);
});
