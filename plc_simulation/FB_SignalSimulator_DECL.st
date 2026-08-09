FUNCTION_BLOCK FB_SignalSimulator
VAR_INPUT
    xEnable          : BOOL := TRUE;
    rCycleTime_s     : REAL := 0.01;
    xFaultEnable     : BOOL := TRUE;
END_VAR

VAR_OUTPUT
    rSimSpeed        : REAL;
    rSimTemp         : REAL;
    rSimVib          : REAL;
    xSimFaultActive  : BOOL;
END_VAR

VAR
    rPhaseSlow       : REAL := 0.0;
    rPhaseFast       : REAL := 0.0;
    rNoise           : REAL;
    
    fbTimerInterval  : TON;
    fbTimerDuration  : TON;
    
    CONST_PI         : REAL := 3.14159265;