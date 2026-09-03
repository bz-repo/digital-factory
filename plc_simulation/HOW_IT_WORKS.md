# How it works
## Structure
- One function block program
- One main program
## Software
- CODESYS V3.5 SP21 Patch 5 -> for building the plc simulation
- CODESYS Control Win v3 -> for live simulation on development pc
- UaExpert -> for testing if variables can be accessed via OPC UA
## Process
The PLC program runs a signal simulator (`FB_SignalSimulator`) to generate synthetic physical measurements and monitors them for alarm conditions in the main routine (`PLC_PRG`).

**1. Function Block Execution & Enable Check**

* `PLC_PRG` executes `fbSimulator` passing input parameters: `xEnable := TRUE`, `rCycleTime_s := 0.01` (10 ms cycle time), and `xFaultEnable := TRUE`.


* Inside `FB_SignalSimulator`, the block checks `xEnable`; if `FALSE`, execution stops immediately.



**2. Waveform & Noise Generation**

* Computes `rPhaseSlow` (a slow 0.2 Hz wave increment) and `rPhaseFast` (a fast 2.5 Hz wave increment), wrapping both values back to zero whenever they reach $2\pi$.


* Calculates a combined pseudo-random value `rNoise` using sine and cosine functions driven by the fast and slow phase values.



**3. Fault Timing Cycle**

* Uses a 15-second timer (`fbTimerInterval`) to periodically trigger a fault event when `xFaultEnable` is `TRUE`.


* Uses a 3-second duration timer (`fbTimerDuration`) to keep the fault state active once triggered.


* Sets `xSimFaultActive` to `TRUE` for the duration of the 3-second window.



**4. Signal Calculation & Fault Overrides**

* Calculates baseline signals under normal conditions: speed (`rSimSpeed`) averages around 2.5, temperature (`rSimTemp`) around 60.0, and vibration (`rSimVib`) around 0.8.


* If `xSimFaultActive` is `TRUE`, the block overrides standard outputs by dropping speed to 0.2, increasing temperature by +35.0, and spiking vibration to 7.5.



**5. Parameter Mapping & Alarm Evaluation**

* `PLC_PRG` reads the simulator outputs and assigns them to local variables: `rAktuelleGeschwindigkeit`, `rAktuelleTemperatur`, and `rAktuelleVibration`.


* Evaluates temperature: if `rAktuelleTemperatur` exceeds 85.0, `xAlarmTemperatur` is set to `TRUE`, otherwise `FALSE`.


* Evaluates vibration: if `rAktuelleVibration` exceeds 3.0, `xAlarmVibration` is set to `TRUE`, otherwise `FALSE`.