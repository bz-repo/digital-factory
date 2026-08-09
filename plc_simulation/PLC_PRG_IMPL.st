// 1. Simulator ausführen (Taskzeit z.B. 10ms = 0.01s)
fbSimulator(
    xEnable := TRUE, 
    rCycleTime_s := 0.01, 
    xFaultEnable := TRUE
);

// 2. Simulierte Werte übernehmen
rAktuelleGeschwindigkeit := fbSimulator.rSimSpeed;
rAktuelleTemperatur 	 := fbSimulator.rSimTemp;
rAktuelleVibration       := fbSimulator.rSimVib;

// 3. Deine Grenzwertüberwachung testen
IF rAktuelleTemperatur > 85.0 THEN
    xAlarmTemperatur := TRUE; // Schlägt an, sobald die Fehler-Injektion feuert!
ELSE
    xAlarmTemperatur := FALSE;
END_IF;

IF rAktuelleVibration > 3.0 THEN
    xAlarmVibration := TRUE;
ELSE
    xAlarmVibration := FALSE;
END_IF;