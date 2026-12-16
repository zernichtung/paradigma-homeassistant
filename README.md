# Paradigma Heating Integration for Home Assistant

[![Last Commit](https://img.shields.io/github/last-commit/zernichtung/paradigma-homeassistant.svg?style=flat)](https://github.com/zernichtung/paradigma-homeassistant/commits/main)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

![Paradigma Integration Logo](logo.png)

> [!NOTE]
> ### Modified copy / Modifizierte Kopie
>
> This repository is a **modified copy** of
> [nussfuellung/paradigma-homeassistant](https://github.com/nussfuellung/paradigma-homeassistant),
> licensed under GPL-3.0 like the original. It is **not** the upstream project.
> Please do **not** report issues from this copy upstream.
> Changes made here are documented in [CHANGES.md](CHANGES.md).
>
> Dieses Repository ist eine **modifizierte Kopie** des oben genannten Projekts und steht
> wie das Original unter der GPL-3.0. Es ist **nicht** das Original; Fehler dieser Kopie
> bitte nicht im Original-Repo melden. Die Änderungen stehen in [CHANGES.md](CHANGES.md).

> [!IMPORTANT]
> **This copy is read-only / Diese Kopie arbeitet ausschließlich lesend.**
> It monitors the heating system and never writes to it: the Modbus hub has no write
> methods, and the `number`, `select`, `switch` and `water_heater` platforms are removed.
> The two enable coils are exposed as binary sensors.
>
> Sie überwacht die Anlage und schreibt nichts: der Modbus-Hub hat keine Schreibmethoden,
> die Plattformen `number`, `select`, `switch` und `water_heater` sind entfernt. Die beiden
> Freigabe-Coils erscheinen als Binärsensoren.

> [!TIP]
> **Installation:** add this repository as a *custom repository* in HACS / Marketplace
> (category: Integration) — see below. Do not install the upstream `Paradigma`
> integration at the same time: both use the domain `paradigma` and would overwrite
> each other.

This is a custom integration for **Paradigma** heating systems for Home Assistant. It communicates locally via **Modbus TCP**.

> [!IMPORTANT]
> **If you previously added your heating system manually via YAML, make sure to remove all old Modbus files/entries from your `configuration.yaml`. Otherwise, the system may block the Modbus communication.**

[🇩🇪 Zur deutschen Beschreibung springen](#german)

---

## 🇬🇧 English Description

### Compatible Devices
This integration is designed for Paradigma controllers that support the "Modbus-Schnittstelle für das Smarthome-System" protocol (Protocol Version 1.1).

- **SystaSmartC II**
- **SystaComfort II**
- **Extensions:** SystaComfort Wood, SystaComfort Pool, SystaExpresso (Fresh water station), EzeeMaster / EMS (Heat Pumps).

### Features

The integration connects to the heating controller (Unit ID 1 & Unit ID 2) and provides a fully modular setup. Hardware detection is mostly automatic, but you can manually enable or disable specific components during configuration.

#### 🌡️ Sensors (Read-Only)
- **Standard:** Outdoor Temp, Flow/Return (HK1), DHW Temp, Buffer (Top/Bottom), Circulation Return.
- **Status & Errors:** Clear-text status messages (fully translated) for Heating Circuits, DHW, Circulation, and Boiler. Dedicated sensor for Controller Error Codes.
- **Optional Components (Selectable):**
    * **Solar:** Collector Temp, Outdoor Temp (Collector), Current Power, Daily Yield, Total Yield.
    * **Heating Circuit 2 (HK2):** Flow/Return, Room Temp, Status.
    * **Heating Circuit 3 (HK3):** Flow/Return, Status (extension SystaComfort Heat; the register table defines no room sensor for HK3).
    * **Boiler (Gas/Oil):** Flow/Return, Operation Hours, Starts, Status.
    * **Wood/Pellet (e.g. PELEO):** Flow/Return, Buffer Top, Pellet Consumption, Operation Hours, Detailed Status messages (e.g., "Burnout", "Ignition").
    * **Heat Pump / EMS:** Current Heat Pump Power, Heater Rod Power, PV Surplus, Grid Limit, Tariff, Model ID, Software Version.
    * **Pool:** Temp, Flow/Return, Status.
    * **Room Sensors:** Room temperatures for HK1 and HK2.
    * **SystaExpresso (Fresh water):** Heat quantity for DHW and Circulation.
    * **Fresh Water Station (SystaExpresso II):** DHW outlet, cold water inlet and buffer inlet temperatures, plus the flow rates on the potable and the buffer side (l/min). Note that *DHW Temperature* (input 3) is the top of the buffer, while the actual tap temperature is *Fresh water station DHW outlet*.

#### 🎛️ Setpoints (Read-Only)
- **Heating Circuits:** target flow temperature for HK1, HK2 and HK3, plus the upper limits configured in the controller.
- **Domestic Hot Water:** DHW setpoint, plus the read-only target values for buffer top and boiler.
- **Heat Pump:** PV surplus, grid limit and the current tariff.

#### 🔘 State Displays
- **DHW Enable** and **Circulation Enable** are binary sensors showing the state of the corresponding coils.

### Installation as a custom repository

> If the upstream **Paradigma** integration is installed, remove it in HACS **first** —
> both use the folder `custom_components/paradigma`.

1.  Open **Marketplace** / **HACS** in Home Assistant.
2.  Three-dot menu (top right) > **Custom repositories**.
3.  Repository: `https://github.com/zernichtung/paradigma-homeassistant`, Type/Category: **Integration**. Click **Add**.
4.  Open the new **Paradigma** entry and click **Download**.
5.  Restart Home Assistant.

Since this repository publishes no GitHub releases, HACS installs the current state of the
`main` branch. To pick up new commits: **Redownload** in HACS, then restart Home Assistant.

### Configuration

1.  Go to **Settings** > **Devices & Services**.
2.  Click **Add Integration** and search for **Paradigma**.
3.  Enter the connection details:
    * **Host:** IP address of your SystaSmartC/Comfort.
    * **Port:** Default is `502`.
    * **Unit ID:** Default is `1`.
4.  **Select your installed components:**
    * The integration will try to auto-detect your setup (e.g., HK2, Boiler).
    * Check or uncheck the boxes for **Solar**, **Heating Circuit 2**, **Heating Circuit 3**, **Pool**, **Room Sensors**, **Boiler**, **Wood/Pellet**, **Heat Pump / EMS**, or **Fresh Water Station** to enable the respective sensors.

> **Note:** You can change these settings at any time by clicking **"Configure"** on the integration entry.

---

<a name="german"></a>
## 🇩🇪 Deutsche Beschreibung

### Kompatible Geräte
Diese Integration unterstützt Paradigma Regelungen, die das Protokoll "Modbus-Schnittstelle für das Smarthome-System" (Protokoll V1.1) unterstützen.

- **SystaSmartC II**
- **SystaComfort II**
- **Erweiterungen:** SystaComfort Wood, SystaComfort Pool, SystaExpresso (Frischwasserstation), EzeeMaster / EMS (Wärmepumpen).

### Funktionen

Die Integration verbindet sich mit dem Heizungsregler (Unit ID 1 & Unit ID 2) und bietet einen modularen Aufbau. Viele Baugruppen werden automatisch erkannt, können aber manuell an- oder abgewählt werden.

#### 🌡️ Sensoren (Nur Lesen)
- **Standard:** Außentemperatur, Vorlauf/Rücklauf (HK1), Warmwasser, Puffer (Oben/Unten), Zirkulation Rücklauf.
- **Status & Störungen:** Klartext-Statusmeldungen (mehrsprachig) für Heizkreise, Warmwasser, Zirkulation und Kessel (z. B. "Heizbetrieb", "Ladung läuft"). Eigener Sensor für Regler-Störcodes.
- **Optionale Komponenten (Wählbar):**
    * **Solar:** Kollektor-Temp, Außentemp (Kollektor), Leistung, Tagesertrag, Gesamtertrag.
    * **Heizkreis 2 (HK2):** Vorlauf/Rücklauf, Raumtemperatur, Status.
    * **Heizkreis 3 (HK3):** Vorlauf/Rücklauf, Status (Erweiterung SystaComfort Heat; für HK3 kennt die Registertabelle keinen Raumfühler).
    * **Kessel (Gas/Öl):** Vorlauf/Rücklauf, Betriebsstunden, Starts, Status.
    * **Holz/Pellets (z.B. PELEO):** Vorlauf/Rücklauf, Puffer Oben, Pelletverbrauch (kg), Betriebsstunden, Detaillierter Status (z.B. "Ausbrand", "Anheizen").
    * **Wärmepumpe / EMS:** Aktuelle Wärmepumpen-Leistung, Heizstab-Leistung, PV-Überschuss, Netzlimit, Tarif, Model-ID, Software-Version.
    * **Pool:** Temp, Vorlauf/Rücklauf, Status.
    * **Raumfühler:** Raumtemperaturen für HK1 und HK2 (falls Fernbedienung vorhanden).
    * **SystaExpresso (Frischwasser):** Wärmemengen-Zähler für Trinkwasser und Zirkulation.
    * **Frischwasserstation (SystaExpresso II):** Austritt Warmwasser, Eintritt Kaltwasser und Eintritt Speicher sowie die Volumenströme auf Trinkwasser- und Speicherseite (l/min). Achtung: *Warmwasser Temperatur* (Input 3) ist der obere Speicherbereich, die tatsächliche Zapftemperatur steht unter *Frischwasserstation Austritt Warmwasser*.

#### 🎛️ Sollwerte (nur Lesen)
- **Heizkreise:** Soll-Vorlauftemperatur für HK1, HK2 und HK3 sowie die im Regler hinterlegten Maximalwerte.
- **Warmwasser:** Warmwasser-Sollwert sowie die Zielwerte für Puffer Oben und Kessel.
- **Wärmepumpe:** PV-Überschuss, Netzlimit und aktueller Tarif.

#### 🔘 Zustandsanzeigen
- **Warmwasser Freigabe** und **Zirkulation Freigabe** zeigen den Zustand der jeweiligen Coils an. Schalten können sie nicht.

### Installation als Custom Repository

> Falls die Original-Integration **Paradigma** installiert ist: **zuerst** in HACS entfernen —
> beide nutzen den Ordner `custom_components/paradigma`.

1.  **Marketplace** / **HACS** in Home Assistant öffnen.
2.  Drei-Punkte-Menü (oben rechts) > **Benutzerdefinierte Repositories**.
3.  Repository: `https://github.com/zernichtung/paradigma-homeassistant`, Typ/Kategorie: **Integration**. Auf **Hinzufügen** klicken.
4.  Den neuen Eintrag **Paradigma** öffnen und **Herunterladen** klicken.
5.  Home Assistant neu starten.

Da dieses Repository keine GitHub-Releases veröffentlicht, installiert HACS den aktuellen
Stand des `main`-Branches. Für neue Commits: in HACS **erneut herunterladen**, danach
Home Assistant neu starten.

### Konfiguration

1.  Gehen Sie zu **Einstellungen** > **Geräte & Dienste**.
2.  Klicken Sie auf **Integration hinzufügen** und suchen Sie nach **Paradigma**.
3.  Geben Sie die Verbindungsdaten ein:
    * **IP-Adresse:** Die IP Ihrer SystaSmartC/Comfort im Netzwerk.
    * **Port:** Standard ist `502`.
    * **Unit ID:** Standard ist `1`.
4.  **Wählen Sie Ihre installierten Komponenten:**
    * Die Integration versucht, Ihre Hardware (z.B. HK2, Kessel) automatisch zu erkennen.
    * Setzen oder entfernen Sie Haken bei **Solar**, **Heizkreis 2**, **Heizkreis 3**, **Pool**, **Raumfühler**, **Kessel**, **Holz/Pellet**, **Wärmepumpe / EMS** oder **Frischwasserstation**, um die entsprechenden Sensoren zu steuern.

> **Hinweis:** Sie können diese Einstellungen jederzeit nachträglich ändern, indem Sie bei der Integration auf **"Konfigurieren"** klicken.

---

### Disclaimer / Haftungsausschluss

This is a private open-source project and **not** an official product of Ritter Energie- und Umwelttechnik GmbH & Co. KG or Paradigma. Use at your own risk.

Dies ist ein privates Open-Source-Projekt und **kein** offizielles Produkt der Ritter Energie- und Umwelttechnik GmbH & Co. KG oder Paradigma. Benutzung auf eigene Gefahr.
