## Requirements and KPPs

### Key Performance Parameters (KPPs)

| ID    | Objective               | Metric                               | Target           | Scenario                                              |
|-------|-------------------------|--------------------------------------|------------------|-------------------------------------------------------|
| KPP-1 | Temperature accuracy    | \|T − T_ref\|                        | ≤ 1.0 °C         | Step to T_ref = 24 °C, T_amb = 15 °C                 |
| KPP-2 | Temperature settling    | t_s (±1.0 °C band)                   | ≤ 8 min          | Step to 24 °C                                        |
| KPP-3 | RH accuracy             | \|RH − RH_ref\|                      | ≤ 5 %RH          | Step to RH_ref = 60 %RH                              |
| KPP-4 | RH settling             | t_s (±5 %RH band)                    | ≤ 12 min         | Step to 60 %RH                                       |
| KPP-5 | Disturbance rejection   | Recovery time                        | ≤ 6 min          | Door open: vent surge for 60 s                       |
| KPP-6 | Energy                  | Average heater duty                  | ≤ 40 %           | T_ref = 24 °C, T_amb = 15 °C                         |
| KPP-7 | Temperature overshoot   | max(T − T_ref) after positive step   | ≤ 2 °C           | Step to T_ref = 24 °C                                |
| KPP-8 | RH overshoot            | max(RH − RH_ref) after positive step | ≤ 8 %RH          | Step to RH_ref = 60 %RH                              |

---

### Functional Requirements (FR)

- **FR-1** – Accept setpoints for temperature (T_ref, °C) and relative humidity (RH_ref, %).
- **FR-2** – Measure indoor T and RH at ≥ 1 Hz; measure ambient T_amb & RH_amb at ≥ 0.2 Hz.
- **FR-3** – Control actuators: heater (0–100%), humidifier (0–100%), vent fan (0–100%).
- **FR-4** – Fault detection: sensor failure, over-temperature (> 45 °C), low water in humidifier; enter safe mode.
- **FR-5** – Log telemetry (T, RH, T_amb, RH_amb, u_heat, u_humid, u_vent) at ≥ 0.2 Hz.

---

### Performance Requirements (PR)

For step changes in setpoints or ambient conditions within the nominal envelope  
(T_amb 5–30 °C, RH_amb 20–90 %RH):

- **PR-1 – Accuracy**  
  \|T − T_ref\| ≤ ±1.0 °C steady state;  
  \|RH − RH_ref\| ≤ ±5 %RH steady state.  
  *Evaluated in: KPP-1, KPP-3.*

- **PR-2 – Settling time (nominal step response)**  
  T settles within ±1.0 °C in ≤ 8 min;  
  RH settles within ±5 %RH in ≤ 12 min.  
  *Evaluated in: KPP-2, KPP-4.*

- **PR-3 – Overshoot**  
  T overshoot ≤ 2 °C;  
  RH overshoot ≤ 8 %RH.  
  *Evaluated in: KPP-7, KPP-8.*

- **PR-4 – Disturbance rejection**  
  After a vent disturbance (door open), recover within 6 min.  
  *Evaluated in: KPP-5.*

- **PR-5 – Energy**  
  Average heater duty ≤ 40 % for T_ref = 24 °C at T_amb = 15 °C  
  (typical 2 m³ greenhouse).  
  *Evaluated in: KPP-6.*

---

### Explanation: PR-2 vs PR-4

- **PR-2 (Nominal step response)** – How fast the closed-loop controller drives T and RH into their tolerance bands after a commanded setpoint step (no disturbance, just a change in the reference).
- **PR-4 (Disturbance rejection)** – How fast the closed loop brings T (and optionally RH) back into the tolerance bands after a disturbance, specifically a 60 s “door open / vent surge” event.

---

### Non-Functional Requirements (NFR)

- **NFR-1 – Cost**: Control electronics + sensors ≤ \$120 (excluding heater & fan).
- **NFR-2 – Maintainability**: Sensors hot-swappable; humidifier water tank easy to refill.
- **NFR-3 – Safety**: Thermal cutoff on heater; GFCI for humidifier; IP rating suitable for condensation.
- **NFR-4 – Standards / EMC**: Basic household EMC limits; wiring per NEC; safe low-voltage controls for actuators.
