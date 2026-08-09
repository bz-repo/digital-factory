PROGRAM PLC_PRG
VAR
    fbSimulator   : FB_SignalSimulator;
    
    rAktuelleGeschwindigkeit : REAL;
    rAktuelleTemperatur      : REAL;
    rAktuelleVibration       : REAL;
    
    xAlarmTemperatur : BOOL;
    xAlarmVibration  : BOOL;
END_VAR