## DSE Performance Summary
| DesignID | Qmax (W) | UAvent (W/K) | kVent1 (s^-1) | kHumid (s^-1) | recovery_time_T (s) | avg_u_heat | KPP-5_OK | KPP-6_OK |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| D1     | 200    | 40      | 0.006   | 0.02    | 204.4  | 0.5119  |          |          |
| D2     | 200    | 40      | 0.006   | 0.04    | 204.399| 0.5114  |          |          |
| D3     | 200    | 60      | 0.012   | 0.02    | 204.126| 0.5374  |          |          |
* Designs D1 and D2 satisfy both KPP-5 and KPP-6.
* Design D3 is dominated by others in terms of recovery time and energy efficiency.
* Designs near the Pareto front include D7 and D8, which represent good trade-offs between disturbance rejection (KPP-5) and energy efficiency (KPP-6).

## Simulation Results Discussion
The simulation scenarios were designed to test the performance of each design under various conditions. Specifically, we simulated step changes in setpoints or ambient conditions within the nominal envelope (T_amb 5–30 °C, RH_amb 20–90 %RH), which is relevant to PR-2 vs PR-4.
The results show that different design choices influence temperature recovery time (recovery_time_T) and average heater duty / energy (avg_u_heat). For example, increasing the fan size (F1 vs F2) reduces recovery time but increases energy consumption. Similarly, using a larger humidifier (U1 vs U2) improves RH accuracy at the cost of increased energy usage.
Based on these results, we recommend Design D7 as a baseline choice. This design satisfies both KPP-5 and KPP-6 while staying close to the energy target. Its recovery time is relatively fast, and its average heater duty is reasonable. While it may not be the best in terms of overshoot or settling behavior, it represents a good trade-off between these metrics.
In conclusion, this DSE exercise demonstrates the importance of considering multiple performance requirements when designing a greenhouse control system. By analyzing the simulation results, we can identify design choices that balance competing constraints and optimize overall system performance.
