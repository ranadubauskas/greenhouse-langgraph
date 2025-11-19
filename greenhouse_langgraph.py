"""
CPS Automated Greenhouse DSE with LangGraph + Llama 3

Agents:
- requirements_design_agent: Text → Requirements + Design Space (design_options.csv + design_points.csv)
- result_analysis_agent: Design + Results → Performance Interpretation + Report Text
"""

from typing import TypedDict, Optional
import json

from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
from pathlib import Path


# ==================== LLM SETUP ====================

llm = ChatOllama(
    model="llama3",
    temperature=0.2,
    num_ctx=8192,
)

# ==================== STATE DEFINITION ====================

class GreenhouseDSEState(TypedDict, total=False):
    # Control flag
    run_analysis: bool

    # Input from human
    problem_text: str              # Informal text description of system & constraints

    # Output from Requirements & Design-Space Agent
    requirements_markdown: str     # Nice structured FR/PR/NFR + KPPs
    design_options_csv: str        # design_options.csv
    design_points_csv: str         # design_points.csv

    # Input after running Modelica for each design point
    sim_results_csv: str           # results.csv with DesignID,recovery_time_T,...

    # Output from Result-Analysis & Reporting Agent
    performance_summary_markdown: str   # KPP pass/fail + tradeoffs
    report_sections_markdown: str       # Draft text for report sections



# ==================== NODE 1: Requirements & Design-Space Agent ====================

def requirements_design_agent(state: GreenhouseDSEState) -> GreenhouseDSEState:
    """
    Takes problem_text and produces:
      - requirements_markdown
      - design_options_csv
      - design_points_csv
    """
    problem_text = state.get("problem_text", "").strip()
    if not problem_text:
        raise ValueError("problem_text is required in state for requirements_design_agent")

    system_prompt = (
        "You are the Requirements & Design-Space Agent for a cyber-physical system (CPS): "
        "an automated greenhouse that controls temperature and relative humidity.\n\n"
        "Your job is to go from informal text to a structured requirements model and a discrete design space "
        "that can be used for Design Space Exploration (DSE)."
    )

    user_prompt = f"""
You are given an informal problem statement for an automated greenhouse CPS:

--- PROBLEM TEXT (FROM HUMAN) ---
{problem_text}
---------------------------------

TASKS (VERY IMPORTANT):

1) Requirements model (markdown)
   - Rewrite and structure the requirements into:
     * Functional Requirements (FR-1, FR-2, ...)
     * Performance Requirements (PR-1, PR-2, ...)
     * Non-Functional Requirements (NFR-1, NFR-2, ...)
   - Define 6–8 Key Performance Parameters (KPP-1..KPP-n), each with:
     * Objective (e.g., temperature accuracy, disturbance rejection)
     * Metric (math expression: e.g., |T - T_ref|)
     * Target (e.g., ≤ 1.0 °C)
     * Scenario (e.g., 'Step to T_ref=24°C, T_amb=15°C')
   - Return this as markdown in a section called "## Requirements and KPPs".

2) Design options table (design_options.csv)
   - Propose a discrete design OPTIONS table called design_options.csv with exactly these columns:
       ID,Component,Subsystem,Option,Param_Qmax_W,Param_kVent1_1_per_s,Param_UAvent_W_per_K,Param_kHumid_1_per_s,Param_Acc_T_C,Param_Acc_RH_pct,Constraints,Est_Cost_USD,Notes
   - Include at least:
       * 2 heater options (e.g., 200 W, 400 W)
       * 2 fan/ventilation options (different UAvent, kVent1)
       * 2 humidifier options (different kHumid)
       * 1–2 indoor sensor options (different accuracy & cost)
       * 1 ambient sensor option
       * 1–2 MCU/controller options
       * 1 control algorithm option (e.g., PI_T_RH)
   - Represent “missing” parameters as empty cells (just leave blank between commas).
   - Make sure all heater/fan/humidifier options include the correct parameter columns.
   - Output MUST be a pure CSV string with a single header row.

3) Design points table (design_points.csv)
   - Now propose a smaller set of concrete DESIGN POINTS that combine the above options for DSE.
   - Use the columns:
       DesignID,Heater,Fan,Humidifier,Param_Qmax_W,Param_UAvent_W_per_K,Param_kVent1_1_per_s,Param_kHumid_1_per_s
   - Each row should:
       * Reference Heater, Fan, Humidifier by their IDs from design_options.csv (e.g., H1, F1, U1)
       * Include the numeric parameter values copied consistently from design_options.csv.
   - Include about 6–8 design points (D1..D8).
   - Output MUST be a pure CSV string with a single header row.

OUTPUT FORMAT (CRITICAL):

Return a single JSON object with keys:
  "requirements_markdown"
  "design_options_csv"
  "design_points_csv"

Example (structure only, not content):

{{
  "requirements_markdown": "## Requirements and KPPs\\n...",
  "design_options_csv": "ID,Component,...\\nH1,...",
  "design_points_csv": "DesignID,Heater,...\\nD1,..."
}}

Do NOT wrap the JSON in backticks. Do not add commentary outside the JSON.
"""

    msg = [{"role": "system", "content": system_prompt},
           {"role": "user", "content": user_prompt}]

    resp = llm.invoke(msg)
    content = resp.content if isinstance(resp.content, str) else "".join(
        part.get("text", "") if isinstance(part, dict) else str(part)
        for part in resp.content
    )
    content = content.strip()

    # If it wrapped in ```...```, strip that
    if "```" in content:
        first = content.find("```")
        last = content.rfind("```")
        if last > first:
            inner = content[first + 3:last].strip()
            if inner.lower().startswith("json"):
                inner = inner[4:].strip()
            content = inner

    # Extract JSON substring between first { and last }
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(
            f"LLM did not return valid JSON in requirements_design_agent. Got:\n{content[:500]}"
        )

    json_str = content[start:end + 1]
    data = json.loads(json_str)

    # Merge with existing state and OVERRIDE CSVs with your canonical versions
    new_state: GreenhouseDSEState = dict(state)
    new_state["requirements_markdown"] = data["requirements_markdown"]
    new_state["design_options_csv"] = data["design_options_csv"]
    new_state["design_points_csv"] = data["design_points_csv"]
    return new_state


# ==================== NODE 2: Result-Analysis & Reporting Agent ====================
def result_analysis_agent(state: GreenhouseDSEState) -> GreenhouseDSEState:
    """
    Takes:
      - requirements_markdown
      - design_options_csv
      - design_points_csv
      - sim_results_csv
    And produces:
      - performance_summary_markdown
      - report_sections_markdown
    """

    requirements_md = state.get("requirements_markdown", "").strip()
    design_options_csv = state.get("design_options_csv", "").strip()
    design_points_csv = state.get("design_points_csv", "").strip()
    sim_results_csv = state.get("sim_results_csv", "").strip()

    if not (requirements_md and design_points_csv and sim_results_csv):
        raise ValueError(
            "requirements_markdown, design_points_csv, and sim_results_csv are required for result_analysis_agent"
        )

    system_prompt = (
        "You are the Result-Analysis & Reporting Agent for an automated greenhouse CPS.\n"
        "You receive:\n"
        "- A requirements/KPPs markdown document (requirements_markdown),\n"
        "- A discrete design options table (design_options.csv),\n"
        "- A design points table (design_points.csv), and\n"
        "- Simulation results for each design (simulation_results.csv).\n\n"
        "Your job is to:\n"
        "- Interpret the performance of each design against the KPPs and PRs,\n"
        "- Compare trade-offs (e.g., heater power, ventilation, humidifier size, cost vs performance), and\n"
        "- Draft technical report text summarizing the Design Space Exploration (DSE) results.\n"
        "Always tie conclusions back to the explicit KPP numbers when relevant (e.g., KPP-5, KPP-6)."
    )

    user_prompt = f"""
You are given:

1) Requirements and KPPs (markdown):

--- REQUIREMENTS & KPPs ---
{requirements_md}
---------------------------

2) Design points (how each DesignID maps to parameters):

--- DESIGN_POINTS.CSV ---
{design_points_csv}
-------------------------

3) Simulation results for each design (from Modelica or similar):

--- SIM_RESULTS.CSV ---
{sim_results_csv}
-----------------------

4) Design points table (concrete combinations used in DSE):
--- DESIGN_POINTS.CSV ---
{design_points_csv}
--------------------------

ASSUMPTIONS & HINTS:
- requirements_markdown defines:
    * Functional Requirements (FR-1..),
    * Performance Requirements (PR-1..),
    * Non-Functional Requirements (NFR-1..),
    * Key Performance Parameters (KPP-1..KPP-8).
- In particular:
    - KPP-5 and PR-4 relate to disturbance recovery (e.g., recovery_time_T),
    - KPP-6 and PR-5 relate to energy / average heater duty (e.g., avg_u_heat),
    - KPP-1..KPP-4 and KPP-7..KPP-8 cover accuracy, settling, and overshoot.
- design_options.csv typically includes columns such as:
    ID,Component,Subsystem,Option,Param_Qmax_W,Param_kVent1_1_per_s,
    Param_UAvent_W_per_K,Param_kHumid_1_per_s,Param_Acc_T_C,Param_Acc_RH_pct,
    Constraints,Est_Cost_USD,Notes
- design_points.csv typically includes columns such as:
    DesignID,Heater,Fan,Humidifier,Param_Qmax_W,Param_UAvent_W_per_K,
    Param_kVent1_1_per_s,Param_kHumid_1_per_s
- simulation_results.csv may include columns such as:
    DesignID,recovery_time_T,req_T_recover_ok,avg_u_heat,req_energy_ok,
    and possibly other metrics (overshoot, RH recovery, etc.).

You may assume that:
- Lower recovery_time_T is better (faster disturbance rejection; related to KPP-5 and PR-4).
- Lower avg_u_heat (or other energy-like metrics) represents better energy efficiency
  (related to KPP-6 and PR-5).
- Boolean columns like req_T_recover_ok or req_energy_ok indicate whether a design
  satisfies specific performance/energy constraints.
- When discussing results, explicitly reference the relevant KPP numbers (e.g., “meets KPP-5 and KPP-6”).

TASKS:

1) Performance summary (markdown)
   - Create a concise markdown section under the header:
       ## DSE Performance Summary
   - Include:
       a) A summary table where each row is a DesignID and columns include:
          - Key parameters: Qmax (heater power), UAvent, kVent1, kHumid
          - Key metrics from simulation_results.csv (e.g., recovery_time_T, avg_u_heat)
          - Pass/fail indicators for important constraints, explicitly tied to KPPs:
              * e.g., KPP-5_OK for disturbance recovery and KPP-6_OK for energy.
       b) A short bullet list that:
          - Highlights which designs satisfy both disturbance-rejection (KPP-5 / PR-4)
            and energy (KPP-6 / PR-5) constraints.
          - Identifies clearly dominated designs (worse in both recovery_time_T and avg_u_heat).
          - Calls out any designs that represent good trade-offs (near-Pareto front),
            and mention the relevant KPPs when explaining these trade-offs.

2) Draft report text (Modelica Simulation + Results)
   - Under a header:
       ## Simulation Results Discussion
   - Write 2–4 paragraphs suitable for a graduate CPS course report that:
       - Briefly summarize the simulation scenarios (e.g., door-open disturbance,
         ambient temperature changes) and tie them to PR-2 vs PR-4 as described
         in the requirements_markdown.
       - Interpret how design choices (e.g., 200 W vs 400 W heater, small vs large fan,
         small vs large humidifier) influenced:
           * Temperature recovery time (recovery_time_T – primarily KPP-5 / PR-4),
           * Average heater duty / energy (avg_u_heat – primarily KPP-6 / PR-5),
           * And, if data is available, overshoot and settling behavior (KPP-1..KPP-4, KPP-7..KPP-8).
       - Recommend one design (or a small set of designs) as a baseline choice, with clear
         justification based on the metrics and explicit references to KPPs
         (e.g., “Design D7 satisfies both KPP-5 and KPP-6 while staying close to the energy target”).
   - Use technical but readable language. Focus on interpreting results, not re-deriving control theory.

OUTPUT FORMAT (CRITICAL):

Return a single JSON object with keys:
  "performance_summary_markdown"
  "report_sections_markdown"

Example of the structure (content is just illustrative):

{{
  "performance_summary_markdown": "## DSE Performance Summary\\n...",
  "report_sections_markdown": "## Simulation Results Discussion\\n..."
}}

Do NOT wrap the JSON in backticks. Do not include any commentary outside of the JSON.
"""
    
    msg = [{"role": "system", "content": system_prompt},
           {"role": "user", "content": user_prompt}]

    resp = llm.invoke(msg)

    # Normalize to plain string
    content = resp.content if isinstance(resp.content, str) else "".join(
        part.get("text", "") if isinstance(part, dict) else str(part)
        for part in resp.content
    )
    content = content.strip()

    # print("RAW LLM OUTPUT (result_analysis_agent):")
    # print(content)

    # Strip code fences if present
    if "```" in content:
        first = content.find("```")
        last = content.rfind("```")
        if last > first:
            inner = content[first + 3:last].strip()
            if inner.lower().startswith("json"):
                inner = inner[4:].strip()
            content = inner

    # Extract JSON substring
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"LLM did not return valid JSON in result_analysis_agent. Got:\n{content[:500]}")

    json_str = content[start:end + 1]

    data = json.loads(json_str)

    new_state: GreenhouseDSEState = dict(state)
    new_state["performance_summary_markdown"] = data["performance_summary_markdown"]
    new_state["report_sections_markdown"] = data["report_sections_markdown"]
    return new_state


# ==================== GRAPH WIRING ====================

def route_from_requirements(state: GreenhouseDSEState) -> str:
    """
    Decide where to go after requirements_design_agent.

    - If run_analysis is True, go to result_analysis_agent.
    - If run_analysis is False or missing, stop (END).
    """
    if state.get("run_analysis"):
        return "result_analysis_agent"
    else:
        return "END"


def build_graph():
    graph = StateGraph(GreenhouseDSEState)

    # Add nodes
    graph.add_node("requirements_design_agent", requirements_design_agent)
    graph.add_node("result_analysis_agent", result_analysis_agent)

    # Conditional edge out of requirements_design_agent
    graph.add_conditional_edges(
        "requirements_design_agent",
        route_from_requirements,
        # possible destinations (must include labels matched by route_from_requirements)
        {
            "result_analysis_agent": "result_analysis_agent",
            "END": END,
        },
    )

    # After result_analysis_agent, always end
    graph.add_edge("result_analysis_agent", END)

    # Set entry point
    graph.set_entry_point("requirements_design_agent")

    return graph.compile()


# ==================== EXAMPLE USAGE ====================

if __name__ == "__main__":
    # 1) Initial informal problem text (you can paste your Overview + FR/PR text here)
    problem_text = """
    Automated Greenhouse CPS
    CS 8395-04
    Rana Dubauskas

    Problem Statement:
    Regulate air temperature and relative humidity inside a small greenhouse (1–5 m³) to meet crop targets under varying ambient weather and plant transpiration.

    We aim to keep:
    - Target Temperature T_ref = 24 °C
    - Target Relative Humidity RH_ref = 60%

    Key Performance Objectives (KPPs):
    Number
    Objective
    Metric
    Target
    Scenario
    KPP-1
    Temperature accuracy
    |T - T_ref|
    ≤ 1.0°C
    Step to T_ref=24°C, T_amb=15°C

    KPP-2
    Temperature settling
    t_s (±1.0°C band)
    ≤ 8 min
    Step to 24°C

    KPP-3
    RH accuracy
    |RH - RH_ref|
    ≤ 5%RH
    Step to RH_ref=60%

    KPP-4
    RH settling
    t_s (±5% band)
    ≤ 12 min
    Step to 60%

    KPP-5
    Disturbance rejection
    Recovery time
    ≤ 6 min
    Door open: vent surge for 60s

    KPP-6
    Energy
    Avg heater duty
    ≤ 40%
    T_ref=24°C, T_amb=15°C

    KPP-7
    Temperature Overshoot
    max(T − T_ref) after a positive step
    ≤ 2 °C
    Step to T_ref=24 °C

    KPP-8
    RH Overshoot
    max(RH − RH_ref) after a positive step
    ≤ 8 %RH
    Step to RH_ref=60%

    Functional Requirements:
    FR-1 - Accept setpoints for temperature (T_ref, °C) and relative humidity (RH_ref, %).
    FR-2 - Measure indoor T and RH at ≥ 1 Hz; measure ambient T_amb & RH_amb at ≥ 0.2 Hz.
    FR-3 - Control actuators: heater (0–100%), humidifier (0–100%), vent fan (0–100%).
    FR-4 - Fault detection: sensor failure, over-temp (>45°C), low water in humidifier; enter safe mode.
    FR-5 - Log telemetry (T, RH, T_amb, RH_amb, u_heat, u_humid, u_vent) at ≥ 0.2 Hz.

    Performance Requirements:
    For step changes in setpoints or ambient conditions within nominal envelope (T_amb 5–30°C, RH_amb 20–90%):

    PR-1 - Accuracy:
    |T - T_ref| ≤ ±1.0°C steady state;
    |RH - RH_ref| ≤ ±5%RH steady state.
    Evaluated in: KPP-1, KPP-3.

    PR-2 - Settling time:
    T settles within ±1.0°C in ≤ 8 min;
    RH settles within ±5% in ≤ 12 min.
    Evaluated in: KPP-2, KPP-4.

    PR-3 - Overshoot:
    T overshoot ≤ 2°C;
    RH overshoot ≤ 8%RH.
    Evaluated in: KPP-7, KPP-8.

    PR-4 - Disturbance rejection:
    After a vent disturbance (door open), recover within 6 min.
    Evaluated in: KPP-5.

    PR-5 - Energy:
    Average heater duty ≤ 40% for T_ref=24°C at T_amb=15°C (typical 2 m³ greenhouse).
    Evaluated in: KPP-6.
    """

    # 2) Build the graph
    app = build_graph()

    # 3) Run first phase: requirements + design space (no simulation results yet)
    initial_state: GreenhouseDSEState = {
        "problem_text": problem_text,
        "run_analysis": False,  # don't run result_analysis_agent yet
    }
    state_after_requirements = app.invoke(initial_state)

    # 4) Print and save the generated requirements and design tables
    print("=== REQUIREMENTS & KPPs ===")
    print(state_after_requirements["requirements_markdown"])
    print("\n=== DESIGN OPTIONS CSV ===")
    print(state_after_requirements["design_options_csv"])
    print("\n=== DESIGN POINTS CSV ===")
    print(state_after_requirements["design_points_csv"])

    here = Path(__file__).parent
    (here / "requirements.md").write_text(
        state_after_requirements["requirements_markdown"], encoding="utf-8"
    )
    (here / "design_options.csv").write_text(
        state_after_requirements["design_options_csv"], encoding="utf-8"
    )
    (here / "design_points.csv").write_text(
        state_after_requirements["design_points_csv"], encoding="utf-8"
    )

    # 5) Try to load simulation_results.csv if it exists
    sim_results_path = here / "simulation_results.csv"
    if sim_results_path.exists():
        sim_results_csv = sim_results_path.read_text(encoding="utf-8")

        state_for_analysis: GreenhouseDSEState = dict(state_after_requirements)
        state_for_analysis["sim_results_csv"] = sim_results_csv
        state_for_analysis["run_analysis"] = True  # router chooses result_analysis_agent

        final_state = app.invoke(state_for_analysis)

        print("\n=== PERFORMANCE SUMMARY ===")
        print(final_state["performance_summary_markdown"])
        print("\n=== REPORT SECTIONS ===")
        print(final_state["report_sections_markdown"])
    else:
        print(f"\n[INFO] simulation_results.csv not found at: {sim_results_path}")
        print("[INFO] Skipping result_analysis_agent.")
        print("[INFO] Once you have Modelica results saved to simulation_results.csv in this folder, rerun this script to generate the performance summary & report text.")
