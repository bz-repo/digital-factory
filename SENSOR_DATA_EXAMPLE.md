# Predictive Maintenance (PdM) in der Halbleiterfertigung: System- & Sensorübersicht

Dieses Dokument bietet eine strukturierte Übersicht über die Einsatzbereiche, technischen Komponenten, eingesetzten Sensorarten, gemessenen Physikalischen Größen, Einheiten sowie KI-Diagnosemethoden für Predictive Maintenance (PdM) entlang der gesamten Halbleiter-Wertschöpfungskette.

---

## Inhaltsverzeichnis
1. [Sub-Fab & Infrastruktur](#1-sub-fab--infrastruktur)
2. [Front-End (Wafer-Prozessierung)](#2-front-end-wafer-prozessierung)
3. [Materialtransport & Automatisierung (AMHS)](#3-materialtransport--automatisierung-amhs)
4. [Back-End (Assembly, Test & Packaging)](#4-back-end-assembly-test--packaging)
5. [Übersicht der Datenquellen & KI-Architekturen](#5-übersicht-der-datenquellen--ki-architekturen)

---

## 1. Sub-Fab & Infrastruktur

| Technische Komponente | Sensorart / Sensortyp | Gemessene Daten & Physikalische Größen | Einheit | KI-Anwendungsziel & Schadensbild |
| :--- | :--- | :--- | :--- | :--- |
| **Vakuumpumpen** *(Trocken- & Turbomolekularpumpen)* | Piezoelektrischer Beschleunigungssensor | Körperschall / Vibrationsspektrum (FFT) | g, mm/s | Lagerverschleiß, Unwucht |
| | Pt100 / Thermoelement (Typ K) | Gehäuse- & Lagertemperatur | °C | Überhitzung durch Blockade |
| | Stromwandler / Hall-Effekt | Motorstromaufnahme & Wirkleistung | A, kW | Festfressen, erhöhter Reibwiderstand |
| | Piezoresistiver Drucksensor | Saug- & Auslassdruck (Vakuum) | mbar, Torr | Dichtigkeitsverlust, Nebenprodukt-Ablagerung |
| **Abgasreinigung** *(Scrubber / Abatement)* | Piezoresistiver Differenzdrucksensor | Differenzdruck über Waschstufe/Filter | ΔP (mbar, Pa) | Verstopfung der Abgasrohre durch Nebenprodukte |
| | Infrarot-Pyrometer / Thermoelement | Burn-Box Flammentemperatur | °C | Flammenabriss, Brennerausfall |
| | Thermischer Massendurchflussmesser | Spülgas- & Sauerstofffluss | slm (Standard-L/min) | Ventilfehlfunktion, Leckage |
| **Kühler & Wärmetauscher** *(Chiller)* | Ultraschall-Durchflussmesser | Kühlmittel-Volumenstrom | L/min | Pumpleistungsverlust, Kavitation |
| | Pt100 Widerstandsthermometer | Vorlauf- & Rücklauftemperatur | °C | Thermischer Effizienzverlust, Drift |
| | MEMS-Vibrationssensor | Kompressor-Schwingungen | g_RMS | Kompressorschaden, Ventilverschleiß |
| **Reinraum-Lüftung** *(Fan Filter Units / FFU)* | Optischer Partikelzähler (OPC) | Schwebstoff-Partikelkonzentration | Partikel/m³ (>0.1 µm) | Filterdurchbruch (HEPA/ULPA) |
| | Differenzdruckmanometer | Druckabfall am Filter | Pa | Filterverstopfung / Beladung |
| | MEMS-Beschleunigungssensor | Lüftermotor-Vibration & Unwucht | mm/s | Lagerschaden an Ventilatoren |
| **Reinstmedien** *(UPW, Gase, Chemikalien)* | Induktiver Leitfähigkeitssensor | Elektrochemische Leitfähigkeit | µS/cm | Wasserverunreinigung |
| | Acoustic Emission / Ultraschall | Leckage-Schallwellen an Ventilen | dB_AE, kHz | Mikro-Leckagen an Rohrleitungen/Ventilen |

---

## 2. Front-End (Wafer-Prozessierung)

| Technische Komponente | Sensorart / Sensortyp | Gemessene Daten & Physikalische Größen | Einheit | KI-Anwendungsziel & Schadensbild |
| :--- | :--- | :--- | :--- | :--- |
| **Photolithografie** *(EUV / DUV Stepper)* | Laser-Interferometer / Kapazitiv | Stage-Positionierungsfehler & Drift | nm, µm/s² | Verschleiß der Linearantriebe/Guides |
| | Fotodioden-Array / Leistungsmesskopf | EUV-Pulsenergie & Intensität | mJ/cm², W | Degeneration der Strahlquelle / Tröpfchengenerator |
| | Dünnschicht-Thermistoren | Optik- & Spiegelthermik | mK, °C | Spiegeldeformation durch Überhitzung |
| **Plasma- & Trockenätzen** *(RIE / ICP)* | RF-Impedanzsonde (V-I Probe) | Komplexe RF-Impedanz, Phase, Leistung | Ω, °, W | Kammerwand-Polymermantel, Plasma-Instabilität |
| | Optische Emissionsspektroskopie (OES) | Emittiertes Lichtspektrum | Wellenlänge λ (nm), Int. | Wand-Degradation, Endpunkterkennung-Drift |
| | Baratron (Kapazitätsmanometer) | Prozesskammer-Druck & Einschwingzeit | mTorr, Pa | Verschleiß des Drosselventils (Butterfly) |
| | Mass Flow Controller (MFC) | Gasdurchfluss-Soll/Ist-Abweichung | sccm | Verstopfung / Drift der Gasinjektoren |
| **CVD / ALD / PVD** *(Dünnschicht)* | In-situ Ellipsometer / QCM | Schichtwachstumsrate & Schichtdicke | Å/s, nm | Duschkopf-Verstopfung, Target-Erosion |
| | Mehrzonen-Thermoelemente | Temperaturprofil der Heizkeramik | °C | Alterung der Heizelemente / Zonenfehler |
| **CMP** *(Chemisch-Mechanisches Polieren)* | Acoustic Emission Sensor (AE) | Hochfrequenter Körperschall | mV_RMS (100 kHz – 1 MHz) | Verschleiß des Polierpads & Konditionierers |
| | Stromwandler (Drehmoment) | Spindel- & Platter-Motorstrom | A, Nm | Reibungsveränderung, Slurry-Kristallisation |
| | Wirbelstromsensor (Eddy Current) | In-situ Metall-Restschichtdicke | Å, nm | Ungleichmäßiger Pad-Abtrag / Durchpolieren |
| **Thermische Öfen** *(Oxidation / Nitridierung)* | Pt/Rh-Thermoelemente (Typ R/S) | Zonentemperatur-Präzision | °C (Präzision ±0.1 °C) | Degradation der Quarzofröhre / Thermoelemente |
| **Ionenimplantation** | Faraday-Cup / Strahlmonitor | Ionenstrahl-Strom & Profil | µA, mA | Filament-Verschleiß der Ionenquelle |
| | Hochspannungsteiler | Extraktionsspannung & Arc-Events | kV, Anz. Bogenüberschläge | Isolationsfehler, Überschläge |

---

## 3. Materialtransport & Automatisierung (AMHS)

| Technische Komponente | Sensorart / Sensortyp | Gemessene Daten & Physikalische Größen | Einheit | KI-Anwendungsziel & Schadensbild |
| :--- | :--- | :--- | :--- | :--- |
| **Overhead Hoist Transport** *(OHT Vehicles)* | 3-Achsen MEMS-Beschleunigungssensor | Schienen-Vibration & Stöße beim Fahren | g, m/s² | Schienenverschmutzung, Radlager-Verschleiß |
| | Inkrementalgeber / Optischer Encoder | Fahr- & Hubpositionsabweichung | mm, m/s | Riemen-Längung, Schlupf im Antrieb |
| | Spannungs- & Stromsensoren | Lade- / Entladekurven der Kondensatoren | V, A | Kapazitätsverlust der Supercaps |
| **FOUP-Greifer & EFEM-Roboter** | Drehmomentsensoren / Motorstrom | Achsgelenk-Stromaufnahme | A, Nm | Getriebeverschleiß, Gelenk-Getriebespiel |
| | Laser-Triangulationssensor | Endeffektor-Positioniergenauigkeit | µm | Roboterarm-Dejustage |
| | Piezoresistiver Vakuumsensor | Vakuum-Haltekraft am Wafer-Greifer | kPa, mbar | Dichtungsverschluss-Verschleiß |

---

## 4. Back-End (Assembly, Test & Packaging)

| Technische Komponente | Sensorart / Sensortyp | Gemessene Daten & Physikalische Größen | Einheit | KI-Anwendungsziel & Schadensbild |
| :--- | :--- | :--- | :--- | :--- |
| **Wafer Dicing** *(Sägen & Laser-Cutting)* | Hochfrequenz-Piezo-Beschleunigung | Sägespindel-Vibration & Unwucht | g, mm/s bei 60.000 U/min | Lagerversagen der Ultra-Präzisionsspindel |
| | Optische Kamerasysteme | Schnittkanten-Verlauf / Out-of-Round | µm | Verschleiß / Ausbruch des Diamantsägeblatts |
| **Die- & Wire-Bonder** | Piezoelektrischer Kraftsensor | Dynamische Bondkraft beim Aufsetzen | N, cN | Verschleiß / Bruch der Bond-Kapillare |
| | Strom-/Spannungsüberwachung | Ultraschall-Transducer-Impedanz | kHz, W, Ω | Degeneration des Piezo-Transducers |
| **Automated Test Equipment** *(ATE)* | 4-Leiter Kelvin-Widerstandsmessung | Kontaktwiderstand der Pogo-Pins | mΩ | Kontamination / Oxidation der Test-Kontaktnadeln |
| | Wegsensoren | Overdrive-Weg der Kontaktkarte | µm | Mechanische Ermüdung der Kontaktnadel-Federn |

---

## 5. Übersicht der Datenquellen & KI-Architekturen

| Datenquelle / Protokoll | Abtastrate | Typische Algorithmen / KI-Modelle |
| :--- | :--- | :--- |
| **SECS/GEM & EDA (Interface A)** | 1 Hz – 100 Hz | Autoencoder (Anomaly Detection), Isolation Forests, LSTM / GRU Networks |
| **Körperschall / Vibration (High-Freq)** | 10 kHz – 100 kHz | FFT / Wavelet Transform + CNN (ResNet, 1D-CNN), Random Forest Feature Classification |
| **FDC (Fault Detection & Classification)** | Run-by-Run / Wafer-level | Multivariate SPC (PCA / PLS), Gradient Boosting (XGBoost/LightGBM) |
| **OES / Spektrometrie (High-Dim)** | Full Spectrum (200–900 nm) | Partial Least Squares (PLS), Convolutional Neural Networks (1D-CNN) |