fbSimulator(
    xEnable := TRUE, 
    rCycleTime_s := 0.01, 
    xFaultEnable := TRUE
);

rAktuelleGeschwindigkeit := fbSimulator.rSimSpeed;
rAktuelleTemperatur 	 := fbSimulator.rSimTemp;
rAktuelleVibration       := fbSimulator.rSimVib;

IF rAktuelleTemperatur > 85.0 THEN
    xAlarmTemperatur := TRUE;
ELSE
    xAlarmTemperatur := FALSE;
END_IF;

IF rAktuelleVibration > 3.0 THEN
    xAlarmVibration := TRUE;
ELSE
    xAlarmVibration := FALSE;
END_IF;