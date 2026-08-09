IF NOT xEnable THEN
    RETURN;
END_IF;

rPhaseSlow := rPhaseSlow + (2.0 * CONST_PI * 0.2 * rCycleTime_s);
IF rPhaseSlow >= (2.0 * CONST_PI) THEN
    rPhaseSlow := rPhaseSlow - (2.0 * CONST_PI);
END_IF;

rPhaseFast := rPhaseFast + (2.0 * CONST_PI * 2.5 * rCycleTime_s);
IF rPhaseFast >= (2.0 * CONST_PI) THEN
    rPhaseFast := rPhaseFast - (2.0 * CONST_PI);
END_IF;

rNoise := (SIN(rPhaseFast * 1.7) * 0.05) + (COS(rPhaseSlow * 4.3) * 0.02);

fbTimerInterval(IN := NOT fbTimerInterval.Q AND xFaultEnable, PT := T#15s);
fbTimerDuration(IN := fbTimerInterval.Q OR fbTimerDuration.IN, PT := T#3s);

IF fbTimerInterval.Q THEN
    fbTimerDuration(IN := TRUE);
END_IF;

IF fbTimerDuration.Q THEN
    fbTimerDuration(IN := FALSE);
END_IF;

xSimFaultActive := fbTimerDuration.IN;

rSimSpeed := 2.5 + (0.3 * SIN(rPhaseSlow)) + rNoise;
rSimTemp  := 60.0 + (3.0 * SIN(rPhaseSlow * 0.5)) + rNoise;
rSimVib   := 0.8 + (0.2 * SIN(rPhaseFast)) + (rNoise * 2.0);

IF xSimFaultActive THEN
    rSimSpeed := 0.2;
    rSimTemp  := rSimTemp + 35.0;
    rSimVib   := 7.5;
END_IF;