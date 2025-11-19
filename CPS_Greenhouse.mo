model Greenhouse_TempHumid_PI
  /*
  //D1
  parameter Real Qmax = 200.0 "Heater max power W";
  parameter Real UAvent = 40.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.006 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.02 "Moisture injection 1/s at full humidifier";

  //D2
  parameter Real Qmax = 200.0 "Heater max power W";
  parameter Real UAvent = 40.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.006 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.04 "Moisture injection 1/s at full humidifier";
  
  //D3
  parameter Real Qmax = 200.0 "Heater max power W";
  parameter Real UAvent = 60.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.012 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.02 "Moisture injection 1/s at full humidifier";
  
  //D4
  parameter Real Qmax = 200.0 "Heater max power W";
  parameter Real UAvent = 60.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.012 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.04 "Moisture injection 1/s at full humidifier";
  
  //D5 
  parameter Real Qmax = 400.0 "Heater max power W";
  parameter Real UAvent = 40.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.006 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.02 "Moisture injection 1/s at full humidifier";
  
  //D6
  parameter Real Qmax = 400.0 "Heater max power W";
  parameter Real UAvent = 40.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.006 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.04 "Moisture injection 1/s at full humidifier";
  
  //D7
  parameter Real Qmax = 400.0 "Heater max power W";
  parameter Real UAvent = 60.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.012 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.02 "Moisture injection 1/s at full humidifier";
  
  //D8
  parameter Real Qmax = 400.0 "Heater max power W";
  parameter Real UAvent = 60.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.012 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.04 "Moisture injection 1/s at full humidifier";
  */
  
  // --- parameters (plant & controller) ---
  //D1 - Substitute:
  parameter Real Qmax = 200.0 "Heater max power W";
  parameter Real UAvent = 40.0 "Extra W/K at full vent";
  parameter Real kVent1 = 0.006 "Extra exchange at full vent 1/s";
  parameter Real kHumid = 0.02 "Moisture injection 1/s at full humidifier";
  
  parameter Real V = 2.0 "Greenhouse volume m3";
  parameter Real Cth = 2500 "Thermal capacitance J/K";
  parameter Real UA0 = 8.0 "Base heat loss W/K";
  parameter Real kVent0 = 0.001 "Base moisture exchange 1/s";
  parameter Real T_ref = 24.0 "Target temperature °C";
  parameter Real RH_ref = 0.60 "Target RH 0..1";
  parameter Real KpT = 14.0 "Temp PI Kp (W/K)";
  parameter Real KiT = 0.04 "Temp PI Ki (W/(K*s))";
  parameter Real KpH = 2.0 "RH PI Kp (1/s)";
  parameter Real KiH = 0.005 "RH PI Ki (1/(s^2))";
  parameter Real tDoor = 600 "Door open time (s)";
  parameter Real durDoor = 60 "Door open duration (s)";

  // --- KPO/requirement settings (edit these for your report) ---
  parameter Real T_band = 1.0 "Allowed ± temperature band around T_ref (°C)";
  parameter Real T_recovery_limit = 360 "Max allowed recovery time after door closes (s)";
  parameter Real max_avg_u_heat = 0.40 "Max allowed average heater duty (fraction, for KPP-6)";

  // --- states/variables ---
  Real T(start = 18) "Indoor temperature °C";
  Real RH(start = 0.50) "Indoor relative humidity 0..1";
  Real xiT(start = 0) "Temp integrator";
  Real xiH(start = 0) "RH integrator";
  Real Tamb "Ambient temperature °C";
  Real RHamb "Ambient RH 0..1";
  Real u_heat(min = 0, max = 1);
  Real u_humid(min = 0, max = 1);
  Real u_vent(min = 0, max = 1);
  Real u_vent_base "Supervisory vent signal before door override";
  Real eT "Temp error K";
  Real eH "Humidity error";
  Real UA "Effective heat loss W/K";
  Real kEx "Effective moisture exchange 1/s";
  Real Qh "Heater power W";
  Real absErrT "abs temperature error";
  Real absErrH "abs RH error";

  // --- Energy / heater duty metrics (for KPP-6) ---
  Real heat_int(start = 0) "Integral of heater command over time";
  Real avg_u_heat "Average heater duty (0..1) over experiment";
  Boolean req_energy_ok "True if avg_u_heat <= max_avg_u_heat";

  // --- KPO measurement signals (temperature recovery for KPP-5) ---
  Boolean door_open, after_door, in_band_T, req_T_recover_met;
  Real t_recover_T(start = -1, fixed = true)
    "Absolute time when T first re-enters band after door closes; -1=not yet";
  Real t_deadline_T "Absolute deadline = (tDoor+durDoor) + T_recovery_limit";
  Real recovery_time_T "Time from door close to recovery (s), -1 if not yet";
  Real req_T_recover_ok "1 if requirement met, else 0 (for easy plotting)";
equation
  // Ambient scenario: a mild step at 300 s (optional)
  Tamb = if time < 300 then 15 else 12;
  RHamb = if time < 300 then 0.40 else 0.50;

  // Door disturbance window and post-disturbance flags
  door_open = time >= tDoor and time < tDoor + durDoor;
  after_door = time >= tDoor + durDoor;

  // Errors & integrators
  eT = T_ref - T;
  eH = RH_ref - RH;
  der(xiT) = eT;
  der(xiH) = eH;

  // PI controls with saturation
  Qh = KpT*eT + KiT*xiT;
  u_heat = max(0, min(1, Qh/Qmax));
  u_humid = max(0, min(1, KpH*eH + KiH*xiH));

  // Vent supervisory logic + door override (single assignment to u_vent)
  u_vent_base = max(0, min(1, (T - T_ref)/3 + (RH - RH_ref)/0.10));
  u_vent = if door_open then 1 else u_vent_base;

  // Coupled losses/exchange
  UA = UA0 + UAvent*u_vent;
  kEx = kVent0 + kVent1*u_vent;

  // Dynamics
  Cth*der(T) = UA*(Tamb - T) + Qmax*u_heat;
  der(RH) = kHumid*u_humid - kEx*(RH - RHamb);

  // Metrics
  absErrT = abs(eT);
  absErrH = abs(eH);

  // --- Energy / heater duty metrics (KPP-6) ---
  der(heat_int) = u_heat;
  avg_u_heat = if time > 0 then heat_int / time else 0;
  req_energy_ok = avg_u_heat <= max_avg_u_heat;

  // --- Requirement evaluation (temperature recovery, KPP-5) ---
  in_band_T = abs(T - T_ref) <= T_band;
  t_deadline_T = (tDoor + durDoor) + T_recovery_limit;
  recovery_time_T = if t_recover_T >= 0 then (t_recover_T - (tDoor + durDoor)) else -1;
  req_T_recover_met = (t_recover_T >= 0) and (t_recover_T <= t_deadline_T);
  req_T_recover_ok = if req_T_recover_met then 1 else 0;
algorithm
  // Capture the first time AFTER the door closes that T re-enters the band
  when {in_band_T and after_door and t_recover_T < 0} then
    t_recover_T := time;
  end when;

  annotation(
    experiment(
      StartTime = 0,
      StopTime = 1800,
      Tolerance = 1e-6,
      Interval = 0.5));
end Greenhouse_TempHumid_PI;
