PROGRAM PLC_PRG
VAR
    fbSimulator   : FB_SignalSimulator;
    
    // Daten für deine Steuerung
    rAktuelleGeschwindigkeit : REAL;
    rAktuelleTemperatur      : REAL;
    rAktuelleVibration       : REAL;
    
    // Alarm-Bits
    xAlarmTemperatur : BOOL;
    xAlarmVibration  : BOOL;
END_VAR