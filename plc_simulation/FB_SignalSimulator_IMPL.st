IF NOT xEnable THEN
    RETURN;
END_IF;

// 1. Phasenfortschaltung berechnen (2 * PI * Frequenz * Zykluszeit)
rPhaseSlow := rPhaseSlow + (2.0 * CONST_PI * 0.2 * rCycleTime_s); // 0.2 Hz (langsam)
IF rPhaseSlow >= (2.0 * CONST_PI) THEN
    rPhaseSlow := rPhaseSlow - (2.0 * CONST_PI);
END_IF;

rPhaseFast := rPhaseFast + (2.0 * CONST_PI * 2.5 * rCycleTime_s); // 2.5 Hz (schnell)
IF rPhaseFast >= (2.0 * CONST_PI) THEN
    rPhaseFast := rPhaseFast - (2.0 * CONST_PI);
END_IF;

// 2. Synthetisches Rauschen überlagern
rNoise := (SIN(rPhaseFast * 1.7) * 0.05) + (COS(rPhaseSlow * 4.3) * 0.02);

// 3. Fehler-Injektion Taktung: Alle 15 Sekunden für 3 Sekunden Störung aktivieren
fbTimerInterval(IN := NOT fbTimerInterval.Q AND xFaultEnable, PT := T#15s);
fbTimerDuration(IN := fbTimerInterval.Q OR fbTimerDuration.IN, PT := T#3s);

IF fbTimerInterval.Q THEN
    fbTimerDuration(IN := TRUE);
END_IF;

IF fbTimerDuration.Q THEN
    fbTimerDuration(IN := FALSE);
END_IF;

xSimFaultActive := fbTimerDuration.IN;

// 4. Normalbetrieb innerhalb des Toleranzfeldes
rSimSpeed := 2.5 + (0.3 * SIN(rPhaseSlow)) + rNoise;           // Normal: 2.2 .. 2.8 m/s
rSimTemp  := 60.0 + (3.0 * SIN(rPhaseSlow * 0.5)) + rNoise;    // Normal: 57.0 .. 63.0 °C
rSimVib   := 0.8 + (0.2 * SIN(rPhaseFast)) + (rNoise * 2.0);   // Normal: 0.6 .. 1.0 mm/s

// 5. Gezielte Fehler einprägen (Absichtliche Abweichungen)
IF xSimFaultActive THEN
    rSimSpeed := 0.2;            // Einbruch: Motor verliert Leistung
    rSimTemp  := rSimTemp + 35.0;// Overheat: Temperaturschock auf > 95 °C
    rSimVib   := 7.5;            // Peak: Extremer Vibrationsspitze (Lagerschaden)
END_IF;