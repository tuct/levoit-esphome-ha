import assert from "node:assert/strict";
import { test } from "node:test";

let Panel;
globalThis.HTMLElement = class {};
globalThis.customElements = { get: () => null, define: (_name, value) => { Panel = value; } };
await import("../custom_components/levoit_esphome/frontend/levoit-esphome-panel.js");

function page(state, preset, model = "NEOCLASSIC650S") {
  const panel = Object.create(Panel.prototype);
  const states = {
    "fan.humidifier": { state, attributes: { preset_mode: preset, preset_modes: ["Manual", "Sleep", "Auto"] } },
    "number.humidity_target": { state: "50", attributes: { min: 20, max: 90, step: 1, unit_of_measurement: "%" } },
    "select.auto_mode": { state: "Smart", attributes: { options: ["Smart", "Turbo", "Moderate", "Gentle"] } },
    "number.timer": { state: "0", attributes: { unit_of_measurement: "min" } },
  };
  for (const [id, st] of Object.entries(states)) st.entity_id = id;
  panel._page = { model, controls: Object.fromEntries(Object.keys(states).map((id) => [id, id])) };
  panel._hass = { states };
  return panel;
}

test("it is a humidifier", () => {
  assert.equal(page("on", "Auto")._humidifier(), true);
});

test("target and Auto preference are locked while it is off", () => {
  const html = page("off", "Auto")._targetSection();
  assert.match(html, /Turn the humidifier on to set it/);
  assert.match(html, /<input type="range"[^>]*disabled/);
  assert.match(html, /<button class="seg on" disabled[^>]*>Smart/);
  assert.doesNotMatch(page("off", "Auto", "CLASSIC300S")._targetSection(), /<input type="range"[^>]*disabled/);
});

test("Sleep keeps its mode, Manual goes to Auto", () => {
  assert.match(page("on", "Sleep")._targetSection(), /data-mode="Sleep"/);
  const manual = page("on", "Manual")._targetSection();
  assert.match(manual, /data-mode="Auto"/);
  assert.doesNotMatch(manual, /disabled/);
});

test("the timer needs the humidifier on", () => {
  assert.match(page("off", "Auto")._timerSection(), /Turn the humidifier on to set one/);
});
