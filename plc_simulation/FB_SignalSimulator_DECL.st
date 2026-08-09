FUNCTION_BLOCK FB_SignalSimulator
VAR_INPUT
    xEnable          : BOOL := TRUE;     // Simulator aktivieren
    rCycleTime_s     : REAL := 0.01;     // Task-Zykluszeit (z. B. 0.01s = 10ms)
    xFaultEnable     : BOOL := TRUE;     // Fehler-Injektion erlauben
END_VAR

VAR_OUTPUT
    rSimSpeed        : REAL;            // Geschwindigkeit in m/s (Nennwert: 2.5 ± 0.3)
    rSimTemp         : REAL;            // Temperatur in °C (Nennwert: 60.0 ± 3.0)
    rSimVib          : REAL;            // Vibration in mm/s (Nennwert: 0.8 ± 0.2)
    xSimFaultActive  : BOOL;            // TRUE, wenn aktuell ein Fehler eingeprägt wird
END_VAR

VAR
    // Phasen für Sinuswellen (0 .. 2*PI)
    rPhaseSlow       : REAL := 0.0;
    rPhaseFast       : REAL := 0.0;
    rNoise           : REAL;
    
    // Timer für zyklische Fehler-Injektion
    fbTimerInterval  : TON;
    fbTimerDuration  : TON;
    
    CONST_PI         : REAL := 3.14159265;