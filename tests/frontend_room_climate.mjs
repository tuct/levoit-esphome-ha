// With Room Climate set up, its panel has the devices' pages and the groups.
import assert from "node:assert/strict";
import { test } from "node:test";

let Panel;
globalThis.HTMLElement = class {};
globalThis.customElements = { get: () => null, define: (_name, value) => { Panel = value; } };
await import("../custom_components/levoit_esphome/frontend/levoit-esphome-panel.js");

function panel(roomClimate) {
  const p = Object.create(Panel.prototype);
  p._data = { devices: [], pending: [], heads: {}, room_climate: roomClimate, last_update_success: true };
  p._hass = { states: {}, callWS: () => new Promise(() => {}) };
  p._loadPage = () => {};
  p._startAdd = () => {};
  return p;
}

function movedTo(p, path) {
  p.route = { prefix: "/levoit-esphome", path };
  return p._movedTo();
}

test("with Room Climate: the devices, their pages and the groups are there", () => {
  const p = panel(true);
  assert.equal(movedTo(p, ""), "/levoit-esphome/config");
  assert.equal(movedTo(p, "/device/bedroom-purifier"), "/room-climate/device/bedroom-purifier");
  assert.equal(movedTo(p, "/bedroom-purifier"), "/room-climate/device/bedroom-purifier");
  assert.equal(movedTo(p, "/groups"), "/room-climate/groups");
  assert.equal(movedTo(p, "/groups/g1"), "/room-climate/groups/g1");
  assert.equal(movedTo(p, "/groups/g1/edit"), "/room-climate/groups/g1/edit");
  assert.equal(movedTo(p, "/groups/new"), "/room-climate/groups/new");
  // Add device and the updates stay
  assert.equal(movedTo(p, "/config"), null);
  assert.equal(movedTo(p, "/add"), null);
});

test("without Room Climate everything stays, with a note where it is going", () => {
  const p = panel(false);
  for (const path of ["", "/device/bedroom-purifier", "/groups", "/groups/g1/edit"])
    assert.equal(movedTo(p, path), null, path);
  assert.match(p._movingNote(), /move to <a href="https:\/\/github\.com\/tuct\/room-climate-ha"/);
  assert.equal(panel(true)._movingNote(), "");
});

test("the tabs: Updates & config, and Room Climate", () => {
  const p = panel(true);
  const root = { innerHTML: "", activeElement: null, querySelector: () => null, querySelectorAll: () => [] };
  Object.defineProperty(p, "shadowRoot", { value: root });
  p.toggleAttribute = () => {};
  p.route = { prefix: "/levoit-esphome", path: "/config" };
  p._render();
  assert.match(root.innerHTML, /class="tab on"[^>]*data-path="\/levoit-esphome\/config">Updates &amp; config/);
  assert.match(root.innerHTML, /data-path="\/room-climate"[^>]*>Room Climate</);
  assert.doesNotMatch(root.innerHTML, />Purifier groups</);
  assert.doesNotMatch(root.innerHTML, />Devices</);
});
