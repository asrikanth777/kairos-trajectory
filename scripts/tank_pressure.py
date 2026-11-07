"""Build results/AE443_tank_pressure_history.xlsx: liquid head n*h and hydrostatic pressure per propellant tank.

Usage (repo root):
    python scripts/tank_pressure.py              # baseline histories, 0.5 s output grid -> ..._history.xlsx
    python scripts/tank_pressure.py --dt 0.01    # baseline re-integrated with RK4 at 0.01 s in all burns, every
                                                 # step written -> ..._history_dt0p01.xlsx
Formulas are computed by Excel on open (fullCalcOnLoad). After a recalculation has been saved, --verify (with the
same --dt) checks the Summary against the Python values:
    python scripts/tank_pressure.py [--dt 0.01] --verify

Sources: baseline Stage2Sim histories (notebooks/AE443_Stage2Sim.ipynb, through TMI); Charlie's tank tables
data/inputs/stage1_burn_fluid_columns.csv, stage2_ascent_fluid_columns.csv, stage2_tmi_fluid_columns.csv
(V -> h geometry only). Physics in src/kairos/tanks.py.
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from kairos import tanks, engine_out as eo  # noqa: E402

OUT = ROOT / "results" / "AE443_tank_pressure_history.xlsx"
CAPS_G = (5.0, 5.5, 6.0)
TANK_LABEL = {"S1_CH4": "Stage 1 CH4", "S1_LOX": "Stage 1 LOX", "S2_CH4": "Stage 2 CH4", "S2_LOX": "Stage 2 LOX"}


def out_path(dt):
    return OUT if dt is None else OUT.with_name(f"{OUT.stem}_dt{str(dt).replace('.', 'p')}.xlsx")


def compute(dt=None):
    """dt None: baseline Stage2Sim histories on a 0.5 s output grid. dt given: baseline re-integrated with RK4 at
    dt in all burns (kairos.tanks.rerun_baseline) and every step written. Returns (g, T, dens, df, P, run_note)."""
    g = eo.load_stage2sim(ROOT / "notebooks" / "AE443_Stage2Sim.ipynb", stop_key="t_teco")
    T = tanks.load_tables(ROOT / "data" / "inputs")
    dens = tanks.check_densities(g["CH"], T)
    base = g["c2"] * np.log(g["y_end"][4] / g["B"]["veh"]["mf_2"])
    if dt is None:
        df = tanks.history(g, T, dt=0.5)
        note = ("Trajectory: baseline Stage2Sim histories (RK4: stage 1 0.1 s, stage-2 ascent 0.5 s, TMI 0.05 s), "
                f"written on a 0.5 s grid per burn. Margin after TMI {base:+.1f} m/s.")
        step = "0.5 s grid per burn"
    else:
        run = tanks.rerun_baseline(g, dt)
        df = tanks.history(g, T, dt=dt, run=run)
        note = (f"Trajectory: baseline re-integrated with RK4 at {dt:g} s in stage 1, stage-2 ascent and TMI (kick held "
                f"at {g['KICK']:.3f}°, stage-2 guidance and TMI ignition re-solved); every step written. Margin after "
                f"TMI {run['margin_after_TMI_ms']:+.3f} m/s vs baseline {base:+.3f} m/s: step-converged.")
        step = f"RK4 {dt:g} s, every step"
    P = tanks.peaks(df, g["g0"]).set_index("tank")
    return g, T, dens, df, P, (note, step)


def build(g, T, dens, df, P, run_note, out):
    note, step = run_note
    from openpyxl import Workbook
    from openpyxl.comments import Comment
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    F = "Arial"
    f_norm, f_bold, f_title = Font(name=F, size=10), Font(name=F, size=10, bold=True), Font(name=F, size=13, bold=True)
    f_input = Font(name=F, size=10, color="0000FF")          # hardcoded inputs / data
    f_link = Font(name=F, size=10, color="008000")           # links to the other sheet
    f_note = Font(name=F, size=9, italic=True, color="555555")
    fill_edit = PatternFill("solid", fgColor="FFFF00")
    fill_head = PatternFill("solid", fgColor="E5E7EB")
    thin = Side(style="thin", color="9CA3AF")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)

    wb = Workbook()
    S = wb.active
    S.title = "Summary"
    Hs = wb.create_sheet("History")

    # ---------------- History ----------------
    cols = ["t [s]", "phase", "t since ignition [s]", "n [-]"]
    tank_cols = {}
    for k in tanks.TANKS:
        c0 = len(cols) + 1
        tank_cols[k] = dict(V=c0, h=c0 + 1, nh=c0 + 2, p=c0 + 3)
        cols += [f"{k} V [m3]", f"{k} h [m]", f"{k} n·h [m]", f"{k} ρ·g0·n·h [kPa]"]
    for j, name in enumerate(cols, 1):
        c = Hs.cell(row=1, column=j, value=name)
        c.font, c.fill, c.alignment, c.border = f_bold, fill_head, Alignment(wrap_text=True, vertical="center"), box
    Hs.row_dimensions[1].height = 42
    n_rows = len(df)
    first, last = 2, n_rows + 1
    # density / g0 cells live on Summary (rows set below); History formulas reference them
    RHO_CELL = {k: f"Summary!$C${8 + i}" for i, k in enumerate(tanks.TANKS)}
    G0_CELL = "Summary!$C$13"
    for i, r in enumerate(df.itertuples(index=False), start=first):
        Hs.cell(row=i, column=1, value=round(float(r.t_s), 4)).font = f_input
        Hs.cell(row=i, column=2, value=r.phase).font = f_input
        Hs.cell(row=i, column=3, value=round(float(r.t_phase_s), 4)).font = f_input
        Hs.cell(row=i, column=4, value=float(r.n_axial)).font = f_input
        for k, cc in tank_cols.items():
            V, h = getattr(r, f"{k}_V_m3"), getattr(r, f"{k}_h_m")
            if np.isnan(V):                                   # stage-1 tanks after MECO: no liquid, no row value
                continue
            Hs.cell(row=i, column=cc["V"], value=float(V)).font = f_input
            Hs.cell(row=i, column=cc["h"], value=float(h)).font = f_input
            L = get_column_letter
            Hs.cell(row=i, column=cc["nh"], value=f"=D{i}*{L(cc['h'])}{i}").font = f_norm
            Hs.cell(row=i, column=cc["p"], value=f"={RHO_CELL[k]}*{G0_CELL}*{L(cc['nh'])}{i}/1000").font = f_norm
    for j in range(1, len(cols) + 1):
        Hs.column_dimensions[get_column_letter(j)].width = 11 if j != 2 else 10
        fmt = {1: "0.00", 3: "0.00", 4: "0.0000"}.get(j, "0.000")
        for i in range(first, last + 1):
            Hs.cell(row=i, column=j).number_format = fmt if j != 2 else "@"
    Hs.freeze_panes = "E2"
    Hs.cell(row=1, column=1).comment = Comment(
        f"Blue: values from code (kairos.tanks.history on the baseline Stage2Sim histories, {step}; "
        "V = m/rho, h from Charlie's V-h tables). Black: formulas. Coast and staging gaps omitted (n ~ 0). "
        "Stage-1 tank cells are blank after MECO.", "AE443")

    # ---------------- Summary ----------------
    S["A1"] = "AE443 Kairos — propellant tank liquid head and hydrostatic pressure (baseline, Apr 6 2033)"
    S["A1"].font = f_title
    S["A2"] = ("Generated by scripts/tank_pressure.py from the baseline Stage2Sim histories and Charlie's tank tables "
               "(data/inputs/*_fluid_columns.csv). Do not hand-edit History; re-run the script.")
    S["A2"].font = f_note
    S["A3"] = note
    S["A3"].font = f_note
    S["A4"] = "Legend:"; S["A4"].font = f_bold
    S["B4"] = "Yellow cells: enter values (structures)."; S["B4"].fill = fill_edit; S["B4"].font = f_norm
    S["D4"] = "Blue: data / sourced inputs"; S["D4"].font = f_input
    S["F4"] = "Black: formulas"; S["F4"].font = f_norm
    S["H4"] = "Green: links to History"; S["H4"].font = f_link

    # constants block (rows 7-13)
    S["A6"] = "Constants"; S["A6"].font = f_bold
    for j, hname in enumerate(["Tank", "", "Density ρ [kg/m3]", "Implied by Charlie (m0 / V_full) [kg/m3]",
                               "m0/ρ − V_full [m3]"], 1):
        if hname:
            c = S.cell(row=7, column=j, value=hname); c.font, c.fill, c.border = f_bold, fill_head, box
            c.alignment = Alignment(wrap_text=True)
    for i, k in enumerate(tanks.TANKS):
        r = 8 + i
        S.cell(row=r, column=1, value=TANK_LABEL[k]).font = f_norm
        c = S.cell(row=r, column=3, value=tanks.RHO[k]); c.font, c.number_format = f_input, "0.0"
        c = S.cell(row=r, column=4, value=float(dens[k][0])); c.font, c.number_format = f_input, "0.000"
        c = S.cell(row=r, column=5, value=float(dens[k][1])); c.font, c.number_format = f_input, "0.0E+00"
    S["C8"].comment = Comment("Per-stage densities, implied by Charlie's propellant masses and initial tank-table "
                              "volumes: S1 LOX 1123.0 vs S2 LOX 1122.9 kg/m3, so V = m/ρ round-trips through each "
                              "stage's table (decision 2026-11-07).", "AE443")
    S["A12"] = "Note: S1 LOX 1123.0 vs S2 LOX 1122.9 kg/m³ — per-stage values, each implied by Charlie's data."
    S["A12"].font = f_note
    S["A13"] = "g0 [m/s2]"; S["A13"].font = f_norm
    c = S["C13"]; c.value, c.font, c.number_format = g["g0"], f_input, "0.00000"

    # peaks (rows 16-20)
    S["A15"] = "Peak liquid head per tank (quasi-static axial)"; S["A15"].font = f_bold
    heads = ["Tank", "max n·h [m]", "T+ at max [s]", "phase", "n at max [-]", "h at max [m]",
             "ρ·g0·max(n·h) = p_hydro,max [kPa]", "Python check: max n·h [m]", "check difference [m]"]
    for j, hname in enumerate(heads, 1):
        c = S.cell(row=16, column=j, value=hname)
        c.font, c.fill, c.border, c.alignment = f_bold, fill_head, box, Alignment(wrap_text=True, vertical="center")
    S.row_dimensions[16].height = 44
    L = get_column_letter
    PEAK_ROW = {}
    for i, k in enumerate(tanks.TANKS):
        r = 17 + i
        PEAK_ROW[k] = r
        cc = tank_cols[k]
        nh = f"History!${L(cc['nh'])}${first}:${L(cc['nh'])}${last}"
        match = f"MATCH(B{r},{nh},0)"
        S.cell(row=r, column=1, value=TANK_LABEL[k]).font = f_norm
        S.cell(row=r, column=2, value=f"=MAX({nh})").font = f_link
        S.cell(row=r, column=3, value=f"=INDEX(History!$A${first}:$A${last},{match})").font = f_link
        S.cell(row=r, column=4, value=f"=INDEX(History!$B${first}:$B${last},{match})").font = f_link
        S.cell(row=r, column=5, value=f"=INDEX(History!$D${first}:$D${last},{match})").font = f_link
        S.cell(row=r, column=6, value=f"=INDEX(History!${L(cc['h'])}${first}:${L(cc['h'])}${last},{match})").font = f_link
        S.cell(row=r, column=7, value=f"=C{8 + i}*$C$13*B{r}/1000").font = f_norm
        c = S.cell(row=r, column=8, value=float(P.loc[k, "max_nh_m"])); c.font = f_input
        S.cell(row=r, column=9, value=f"=B{r}-H{r}").font = f_norm
        for j, fmt in zip(range(2, 10), ["0.000", "0.0", "@", "0.000", "0.000", "0.0", "0.000", "0.0E+00"]):
            S.cell(row=r, column=j).number_format = fmt
            S.cell(row=r, column=j).border = box
        S.cell(row=r, column=1).border = box
    S["A21"] = ("Stage-1 tanks peak at liftoff (full, n = 1.46). Stage-2 tanks peak during the stage-1 burn: full "
                "tanks under the stage-1 acceleration cap, held from the S1 throttle-down to MECO (T+176.5 to "
                f"T+178.7 s). n = 6 − D/(m g0) rises toward 6 as the residual drag fades, so the maximum falls at MECO "
                f"(the hold is flat to < 0.01 %; {step}).")
    S["A21"].font = f_note

    # design pressure (rows 24-28): editable FS_burst, p_MEOP, k_dyn
    S["A23"] = "Design pressure (structures): p_design = FS_burst × (p_MEOP + k_dyn × p_hydro,max)"
    S["A23"].font = f_bold
    heads = ["Tank", "FS_burst [-]", "p_MEOP [kPa]", "k_dyn [-]", "p_hydro,max [kPa]", "p_design [kPa]"]
    for j, hname in enumerate(heads, 1):
        c = S.cell(row=24, column=j, value=hname)
        c.font, c.fill, c.border, c.alignment = f_bold, fill_head, box, Alignment(wrap_text=True)
    for i, k in enumerate(tanks.TANKS):
        r = 25 + i
        S.cell(row=r, column=1, value=TANK_LABEL[k]).font = f_norm
        for j in (2, 3, 4):
            c = S.cell(row=r, column=j)
            c.fill, c.font, c.border = fill_edit, f_input, box
            c.number_format = "0.00" if j != 3 else "0.0"
        c = S.cell(row=r, column=5, value=f"=G{PEAK_ROW[k]}"); c.font, c.number_format, c.border = f_norm, "0.0", box
        c = S.cell(row=r, column=6, value=f'=IF(COUNT(B{r}:D{r})<3,"enter inputs",B{r}*(C{r}+D{r}*E{r}))')
        c.font, c.number_format, c.border = f_bold, "0.0", box
        S.cell(row=r, column=1).border = box
    S["B25"].comment = Comment("Enter FS_burst, p_MEOP [kPa] and k_dyn for each tank (structures). p_design shows "
                               "'enter inputs' until all three are filled. Formula from structures.", "AE443")
    S["A29"] = ("Units: FS_burst and k_dyn dimensionless; p_MEOP in kPa (maximum expected operating ullage "
                "pressure). k_dyn covers what this quasi-static head omits: staging/MECO transients, slosh, lateral load.")
    S["A29"].font = f_note

    # S2 peak head vs stage-1 acceleration cap (rows 32-36)
    S["A31"] = "Stage-2 peak head vs stage-1 acceleration cap"; S["A31"].font = f_bold
    heads = ["S1 cap [g]", "S2 CH4 max n·h [m]", "S2 CH4 p_hydro,max [kPa]", "S2 LOX max n·h [m]",
             "S2 LOX p_hydro,max [kPa]"]
    for j, hname in enumerate(heads, 1):
        c = S.cell(row=32, column=j, value=hname)
        c.font, c.fill, c.border, c.alignment = f_bold, fill_head, box, Alignment(wrap_text=True)
    rc, rl = PEAK_ROW["S2_CH4"], PEAK_ROW["S2_LOX"]
    for i, cap in enumerate(CAPS_G):
        r = 33 + i
        c = S.cell(row=r, column=1, value=cap); c.font, c.number_format, c.border = f_input, "0.0", box
        for j, (pr, rho_row) in zip((2, 4), ((rc, 10), (rl, 11))):
            S.cell(row=r, column=j, value=f"=$A{r}*$F${pr}").number_format = "0.000"
            S.cell(row=r, column=j + 1, value=f"=$C${rho_row}*$C$13*{L(j)}{r}/1000").number_format = "0.0"
            for jj in (j, j + 1):
                S.cell(row=r, column=jj).font, S.cell(row=r, column=jj).border = f_norm, box
    S["A36"] = ("Scales linearly with the cap: the stage-2 tanks are full during stage 1 and the stage-1 acceleration "
                "is held at the cap until MECO, so max n·h = cap × h_full (h_full = F19, F20). The 6.0 g row "
                "reproduces the peak table to < 1 mm (the peak has n = 6 − D/(m g0), residual drag at MECO ≈ 3e-5 g). Only the head is scaled; the trajectory and margin at other caps are "
                "not re-run here (Stage2Sim §9 has 4.5 g and 5.0 g cases).")
    S["A36"].font = f_note
    S["G33"] = "check 6.0 g row − peak [m] (< 1e-3):"; S["G33"].font = f_note
    S["H33"] = f"=MAX(ABS(B35-B{rc}),ABS(D35-B{rl}))"; S["H33"].number_format = "0.0E+00"; S["H33"].font = f_norm

    # assumptions (rows 39+)
    S["A38"] = "Assumptions and sources"; S["A38"].font = f_bold
    notes = [
        "Baseline Apr 6 2033, 250 km, C3 8.43, 6 g cap. " + note + " Coast and the 4 s staging gap omitted "
        "(n ≈ 0; settling not modelled).",
        "Axial load n = (T − D)/(m g0): stage 1 with D = q·S_ref·C_D(Mach) (thrust along the air-relative velocity); "
        "stage 2 and TMI without drag (as Stage2Sim). Quasi-static only: no slosh, lateral load or transients.",
        "Propellant per tank: stage propellant remaining split by the stage mixture ratio (S1 3.6, S2 3.0, Charlie's "
        "masses), constant over the burn; no residuals or boil-off. TMI starts 112 kg lighter than SECO-1 "
        "(Stage2Sim books the yaw penalty as propellant).",
        "h from Charlie's V–h tables (geometry only, not his timeline; his S2 run ends at the 736 kg reserve). "
        "h is the liquid height above the tank bottom; feed-line head and ullage pressure (→ p_MEOP) not included.",
        "Tables verified strictly monotonic; stage-2 ascent and TMI tables join exactly; m0/ρ matches each table's "
        "full volume within 1e-5 m³ (column E above).",
    ]
    for i, t in enumerate(notes):
        c = S.cell(row=39 + i, column=1, value=f"{i + 1}. {t}"); c.font = f_note
    widths = [16, 13, 14, 16, 14, 15, 18, 15, 13]
    for j, w in enumerate(widths, 1):
        S.column_dimensions[L(j)].width = w
    wb.calculation.fullCalcOnLoad = True          # Excel computes every formula on open
    wb.save(out)
    return n_rows


def verify(P, out):
    """Read the recalculated workbook and compare Summary to the Python peaks."""
    from openpyxl import load_workbook
    wb = load_workbook(out, data_only=True)
    S = wb["Summary"]
    for i, k in enumerate(tanks.TANKS):
        r = 17 + i
        got = dict(nh=S.cell(r, 2).value, t=S.cell(r, 3).value, ph=S.cell(r, 4).value, n=S.cell(r, 5).value,
                   h=S.cell(r, 6).value, p=S.cell(r, 7).value)
        exp = P.loc[k]
        assert abs(got["nh"] - exp.max_nh_m) < 1e-9, (k, got, exp)
        assert abs(got["t"] - exp.t_s) < 1e-3 and got["ph"] == exp.phase, (k, got)
        assert abs(got["p"] - exp.p_hydro_max_kPa) < 1e-6, (k, got)
        assert S.cell(25 + i, 6).value == "enter inputs"
        print(f"{k}: max n·h {got['nh']:.3f} m at T+{got['t']:.1f} s ({got['ph']}), n {got['n']:.3f}, h {got['h']:.3f} m, "
              f"p_hydro,max {got['p']:.1f} kPa  [matches Python]")
    print("cap table:")
    for r in (33, 34, 35):
        print(f"  {S.cell(r, 1).value:.1f} g: S2 CH4 {S.cell(r, 2).value:.2f} m / {S.cell(r, 3).value:.1f} kPa, "
              f"S2 LOX {S.cell(r, 4).value:.2f} m / {S.cell(r, 5).value:.1f} kPa")
    assert S["H33"].value < 1e-3, S["H33"].value          # residual drag at MECO: n = 6 - D/(m g0)
    print(f"6.0 g row reproduces peaks (diff {S['H33'].value:.1e} m, residual MECO drag); p_design cells read 'enter inputs'")


if __name__ == "__main__":
    dt = float(sys.argv[sys.argv.index("--dt") + 1]) if "--dt" in sys.argv else None
    out = out_path(dt)
    g, T, dens, df, P, run_note = compute(dt)
    print(run_note[0])
    if "--verify" in sys.argv:
        verify(P, out)
    else:
        n = build(g, T, dens, df, P, run_note, out)
        print(f"wrote {out.relative_to(ROOT)} ({n} history rows); Excel computes formulas on open")
        print(P[["max_nh_m", "t_s", "phase", "n_axial", "h_m", "p_hydro_max_kPa"]].to_string(float_format=lambda v: f"{v:.4f}"))
