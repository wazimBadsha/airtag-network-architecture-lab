(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const state = { ownerToken: "", currentDeviceId: "", keys: new Map(), map: null, markerLayer: null };
  const toast = (message) => {
    $("toast").textContent = message;
    $("toast").classList.add("visible");
    window.setTimeout(() => $("toast").classList.remove("visible"), 3500);
  };
  const encode = (buffer) => {
    const bytes = new Uint8Array(buffer);
    let binary = "";
    for (const byte of bytes) binary += String.fromCharCode(byte);
    return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
  };
  const decode = (value) => {
    const normalized = value.replace(/-/g, "+").replace(/_/g, "/");
    const binary = atob(normalized + "=".repeat((4 - normalized.length % 4) % 4));
    return Uint8Array.from(binary, (char) => char.charCodeAt(0));
  };
  async function api(path, options = {}, token = state.ownerToken) {
    const response = await fetch(path, {
      ...options,
      headers: {
        ...(options.headers || {}),
        Authorization: "Bearer " + token,
        ...(options.body ? { "Content-Type": "application/json" } : {})
      }
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.error || ("Request failed (" + response.status + ")"));
    return body;
  }
  function setConnected(connected) {
    $("create-device-button").disabled = !connected;
    $("refresh-button").disabled = !connected;
    $("device-select").disabled = !connected;
    $("load-reports-button").disabled = !connected || !state.currentDeviceId;
    $("connection-status").textContent = connected
      ? "Connected. The owner credential is held in page memory."
      : "The token stays in this page's memory and is sent only to this API.";
  }
  async function connect() {
    state.ownerToken = $("owner-token").value.trim();
    if (!state.ownerToken) throw new Error("Enter the owner API token.");
    await api("/api/devices");
    setConnected(true);
    await loadDevices();
    toast("Connected to Beacon Lab.");
  }
  async function loadDevices() {
    const result = await api("/api/devices");
    const select = $("device-select");
    select.innerHTML = "";
    if (!result.devices.length) {
      select.add(new Option("No devices enrolled yet", ""));
      state.currentDeviceId = "";
      $("load-reports-button").disabled = true;
      return;
    }
    select.add(new Option("Select a beacon…", ""));
    for (const device of result.devices) select.add(new Option(device.name + " · " + device.id.slice(0, 8), device.id));
    if (state.currentDeviceId && result.devices.some((device) => device.id === state.currentDeviceId)) select.value = state.currentDeviceId;
  }
  async function enrollDevice() {
    const name = $("device-name").value.trim();
    if (!name) throw new Error("Give the beacon a name.");
    if (!window.crypto?.subtle) throw new Error("Web Crypto requires HTTPS or localhost.");
    const pair = await crypto.subtle.generateKey({
      name: "RSA-OAEP", modulusLength: 3072,
      publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256"
    }, true, ["encrypt", "decrypt"]);
    const publicDer = await crypto.subtle.exportKey("spki", pair.publicKey);
    const privateDer = await crypto.subtle.exportKey("pkcs8", pair.privateKey);
    const registered = await api("/api/devices", {
      method: "POST",
      body: JSON.stringify({ name, publicKey: encode(publicDer) })
    });
    const keyFile = {
      format: "beacon-lab-owner-key-v1",
      algorithm: "RSA-OAEP-3072-SHA256",
      deviceId: registered.id,
      privateKeyPkcs8Base64Url: encode(privateDer)
    };
    state.keys.set(registered.id, await crypto.subtle.importKey(
      "pkcs8", decode(keyFile.privateKeyPkcs8Base64Url),
      { name: "RSA-OAEP", hash: "SHA-256" }, true, ["decrypt"]
    ));
    downloadKeyFile(keyFile, registered.name);
    $("key-download").hidden = false;
    $("key-download").textContent = "Owner key file downloaded. Keep it safe: the server cannot recover your private key. Import this file after reopening the dashboard.";
    $("device-name").value = "";
    state.currentDeviceId = registered.id;
    await loadDevices();
    $("device-select").value = registered.id;
    $("load-reports-button").disabled = false;
    $("device-status").textContent = "Enrolled " + registered.name + ". The private key remains in this browser session and the downloaded owner key file.";
    toast("Beacon registered. Store the downloaded private key securely.");
  }
  function downloadKeyFile(keyFile, name) {
    const blob = new Blob([JSON.stringify(keyFile, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = name.toLowerCase().replace(/[^a-z0-9]+/g, "-") + "-owner-key.json";
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  async function importKeyFile(file) {
    const keyFile = JSON.parse(await file.text());
    if (keyFile.format !== "beacon-lab-owner-key-v1" || keyFile.algorithm !== "RSA-OAEP-3072-SHA256" ||
        !keyFile.deviceId || !keyFile.privateKeyPkcs8Base64Url) {
      throw new Error("This is not a valid Beacon Lab owner key file.");
    }
    const privateKey = await crypto.subtle.importKey(
      "pkcs8", decode(keyFile.privateKeyPkcs8Base64Url),
      { name: "RSA-OAEP", hash: "SHA-256" }, true, ["decrypt"]
    );
    state.keys.set(keyFile.deviceId, privateKey);
    state.currentDeviceId = keyFile.deviceId;
    await loadDevices();
    $("device-select").value = keyFile.deviceId;
    $("load-reports-button").disabled = false;
    $("device-status").textContent = "Private key imported for " + keyFile.deviceId + ".";
    toast("Owner private key imported into this page session.");
  }
  async function decryptEnvelope(envelope, privateKey) {
    const rawKey = await crypto.subtle.decrypt({ name: "RSA-OAEP" }, privateKey, decode(envelope.wrappedKey));
    const aesKey = await crypto.subtle.importKey("raw", rawKey, { name: "AES-GCM" }, false, ["decrypt"]);
    const plaintext = await crypto.subtle.decrypt(
      { name: "AES-GCM", iv: decode(envelope.nonce), tagLength: 128 },
      aesKey, decode(envelope.ciphertext)
    );
    return JSON.parse(new TextDecoder().decode(plaintext));
  }
  function validatePayload(payload, report) {
    if (!payload || payload.schemaVersion !== 1 || payload.deviceId !== state.currentDeviceId) {
      throw new Error("decrypted payload device identity does not match this report");
    }
    if (payload.observedAt !== report.observedAt ||
        Number(payload.accuracyMeters) !== Number(report.accuracyMeters)) {
      throw new Error("decrypted payload metadata does not match the report");
    }
    const location = payload.location;
    if (!location || !Number.isFinite(location.latitude) || !Number.isFinite(location.longitude) ||
        location.latitude < -90 || location.latitude > 90 ||
        location.longitude < -180 || location.longitude > 180) {
      throw new Error("decrypted coordinates are invalid");
    }
    return location;
  }
  function initializeMap() {
    if (!window.L || state.map) return;
    $("map").innerHTML = "";
    state.map = L.map("map").setView([20, 0], 2);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(state.map);
    state.markerLayer = L.layerGroup().addTo(state.map);
  }
  async function loadReports() {
    if (!state.currentDeviceId) throw new Error("Select a beacon first.");
    const privateKey = state.keys.get(state.currentDeviceId);
    const result = await api("/api/devices/" + encodeURIComponent(state.currentDeviceId) + "/reports?limit=200");
    const tbody = $("reports-body");
    tbody.innerHTML = "";
    initializeMap();
    if (state.markerLayer) state.markerLayer.clearLayers();
    let decrypted = 0;
    for (const report of result.reports) {
      let locationText = "Private key not imported";
      let source = "Encrypted";
      if (privateKey) {
        try {
          const payload = await decryptEnvelope(report.envelope, privateKey);
          const location = validatePayload(payload, report);
          source = payload.observationSource || "Unknown";
          locationText = Number(location.latitude).toFixed(5) + ", " + Number(location.longitude).toFixed(5);
          decrypted += 1;
          if (state.markerLayer) {
            L.marker([location.latitude, location.longitude])
              .bindPopup("<strong>" + escapeHtml(payload.deviceId) + "</strong><br>" +
                escapeHtml(report.observedAt) + "<br>±" + report.accuracyMeters + " m")
              .addTo(state.markerLayer);
          }
        } catch (_error) {
          locationText = "Unable to decrypt or validate with imported key";
        }
      }
      const row = document.createElement("tr");
      [new Date(report.observedAt).toLocaleString(), new Date(report.receivedAt).toLocaleString(),
       "±" + report.accuracyMeters + " m", locationText, source].forEach((value) => {
        const cell = document.createElement("td");
        cell.textContent = value;
        row.appendChild(cell);
      });
      tbody.appendChild(row);
    }
    if (!result.reports.length) {
      tbody.innerHTML = '<tr><td colspan="5" class="empty-cell">No observations yet. Run the synthetic observer or optional BLE gateway.</td></tr>';
    }
    $("report-count").textContent = result.reports.length + " reports · " + decrypted + " decrypted";
    if (state.map && decrypted && state.markerLayer) {
      const markers = [];
      state.markerLayer.eachLayer((layer) => markers.push(layer));
      if (markers.length) state.map.fitBounds(L.featureGroup(markers).getBounds().pad(0.2), { maxZoom: 15 });
    }
    if (!privateKey && result.reports.length) {
      $("device-status").textContent = "Import the matching owner key file to decrypt coordinates. The API returned encrypted envelopes only.";
    }
    toast("Loaded " + result.reports.length + " encrypted reports; decrypted " + decrypted + ".");
  }
  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[char]);
  }
  $("connect-button").addEventListener("click", () => connect().catch((error) => toast(error.message)));
  $("refresh-button").addEventListener("click", () => loadDevices().catch((error) => toast(error.message)));
  $("create-device-button").addEventListener("click", () => enrollDevice().catch((error) => toast(error.message)));
  $("device-select").addEventListener("change", (event) => {
    state.currentDeviceId = event.target.value;
    $("load-reports-button").disabled = !state.currentDeviceId;
    $("device-status").textContent = state.keys.has(state.currentDeviceId)
      ? "Matching owner key is available in this browser session."
      : "Import the matching owner key file to decrypt coordinates.";
  });
  $("key-file").addEventListener("change", (event) => {
    const file = event.target.files?.[0];
    if (file) importKeyFile(file).catch((error) => toast(error.message));
    event.target.value = "";
  });
  $("load-reports-button").addEventListener("click", () => loadReports().catch((error) => toast(error.message)));
})();
