# DNA Mutation Detector for Sickle Cell Disease (ADLD Lab EL), version 2, 16 Dec 2026

Team: Lakkuru Ramteja (1RV25CS093), Kushal M R (1RV25CS091), Manas Saxena (1RV25CS096)

## What is in this folder
| Path | What it is |
|---|---|
| `logisim/DNA_Detector.circ` | The whole circuit in ONE Logisim-evolution file: a one-screen front panel plus the `Detector_Core` sheet (5 stages) |
| `DEMO_GUIDE.md` | How to run the demo, what each patient shows, and what to say for each block |
| `report/DNA_Mutation_Detector_EL_Report.pdf` | 20-page project report (`.docx` beside it to edit) |
| `report/DNA_Mutation_Detector_Presentation.pptx` | Presentation in the RVCE template, with speaker notes for three people |
| `report/DNA_Mutation_Detector_Study_Guide.pptx` | Study slides for the team: requirements, biology, every circuit block, demo steps, likely questions (not for presenting) |
| `report/DNA_Mutation_Detector_Paper.pdf` | 6-page IEEE-style research paper |
| `report/EL_Abstract_3_pages.pdf` | 3-page abstract: title, block diagram, components, tools, working, outcomes |
| `report/EL_Poster_A1.pdf` | A1 portrait poster |
| `report/figs/` | Timing, mutation-class and latency figures (PDF and PNG) |
| `report/latex_source/` | LaTeX source of paper and abstract (upload the folder to Overleaf to edit). `poster.tex` there is the older poster |
| `report/poster_source/` | Source of the current poster: `gen.py` writes `poster.html`, `make_pdf.js` turns it into the PDF |
| `web/` | DNA scanner website: a 3D front end for the same circuit |
| `verilog/` | Same design in Verilog, testbenches, Basys 3 wrapper and pin file |
| `checker/` | Python golden model, circuit simulator/checker, figure script |

## DNA scanner website
Shows the DNA moving through a scanner, the codons side by side, the five circuit stages with live values, a waveform and the verdict. Click any DNA letter to make your own mutation.
- **Without Logisim:** open `web/index.html` in Chrome or Edge. The page simulates the gates and flip-flops exported from `DNA_Detector.circ`. No internet needed.
- **With real Logisim behind it (Windows):** double-click `web/live/start-live.bat`. It finds `logisim-evolution-...-all.jar`, loads the circuit and opens the page, which then says "Live: Logisim 3.7.2". Needs Java 16 or newer. If Logisim stops, the page says so and carries on by itself.
- **Mac or Linux:** `java -cp logisim-evolution-3.7.2-all.jar:web/live/bridge.jar LogisimBridge logisim/DNA_Detector.circ web`, then open http://localhost:8086.

A run is computed as soon as you pick a patient, and Scan plays it back at a speed you can follow.

If you edit the circuit, run `python3 web/tools/export_netlist.py`, then `node web/tools/verify.js logisim-evolution-3.7.2-all.jar`. That compares the page's engine with Logisim on 44 wires at every clock. On 29 Dec: 518 runs, 87,437 clock samples, 0 mismatches on both 3.7.2 and 3.9.0.

## Run the demo in Logisim (3.7 or later)
Full step-by-step demo and viva script: **`DEMO_GUIDE.md`**.
1. Open `logisim/DNA_Detector.circ`. You land on the front panel (`DNA_Detector`): controls, one detector chip, result panel.
2. Once: Simulate > Auto-Tick Frequency > 64 Hz, then Ctrl+K to start the clock (Start/Reset are push buttons and need a running clock).
3. Hand tool: click the bits of PATIENT (e.g. 011 = 3), click Start, wait about 5 s for REPORT, read the VERDICT.
4. Next patient: click Reset, set PATIENT, click Start.
5. To explain the inside: right-click the chip > View Detector_Core. It is laid out as 5 stages, left to right.

| No. | Patient | Expected verdict |
|---|---|---|
| 0 | Healthy | NORMAL |
| 1 | Silent change GAG>GAA at codon 6, one copy | NORMAL (change shown as Silent) |
| 2 | Sickle trait (AS) | CARRIER |
| 3 | Sickle cell disease (SS) | AFFECTED |
| 4 | Beta-thal trait, TGG>TAG at codon 15, one copy | CARRIER |
| 5 | Beta-thal major, both copies | AFFECTED, stops at codon 15 (63 clocks) |
| 6 | Sickle/beta-thal | AFFECTED |
| 7 | HbE/beta-thal | AFFECTED |

## What changed from version 1 (11 Dec)
- Bug fix: v1 stopped reading at the first STOP codon in either copy, so it missed a harmful change later in the other copy (patient 7 read as CARRIER). Each copy now has its own DONE flip-flop. On 100,000 random two-copy patients v1 was wrong 1.82% of the time.
- One file with a 3-bit patient selector instead of separate test files; cleaner labelled top level and a result panel.
- Verilog version, self-checking testbenches and an optional Basys 3 build.
- Note: the beta-thal TRAIT case (one copy) now takes the full 168 clocks; only a stop in BOTH copies finishes early (63 clocks). The old report said 63 for the codon-15 case.

## Re-run the checks
```
cd checker
python3 test.py ../logisim/DNA_Detector.circ              # unit tests + 8 patients
python3 test.py ../logisim/DNA_Detector.circ --all pairs=5000   # + 450 single changes + 5,000 random
python3 figs.py                                           # redraw report/figs
cd ../verilog
python3 gen_vectors.py 10000                              # writes test vectors (about 7 MB)
iverilog -g2012 -o patients.vvp tb_patients.v rtl.v && vvp patients.vvp
iverilog -g2012 -o regr.vvp tb_regression.v rtl.v && vvp regr.vvp
```
Results on 16 Dec: FSM 128/128, classifier 4,096/4,096, 8 patients correct, 450 single changes (116 silent, 320 missense, 14 nonsense) and 10,458 Verilog cases with 0 mismatches.

## FPGA (optional, Basys 3)
Add `verilog/rtl.v`, `genetic_code.vh`, the three `.hex` files and `basys3_top.v` to a Vivado project (top = `basys3_top`) with `basys3.xdc`. SW2..0 patient, SW15 slow mode (4 steps per second), SW4..3 display select, BTNC Start, BTNU Reset. Yosys estimate: 226 LUTs and 113 flip-flops. Vivado was not run.

## Row for the teacher's EL sheet (for you to paste)
- Title: Design and Implementation of a Digital Logic-Based DNA Mutation Detector for Sickle Cell Disease
- Team: Lakkuru Ramteja (1RV25CS093), Kushal M R (1RV25CS091), Manas Saxena (1RV25CS096)
- Domain: Digital system design in Logisim, with optional FPGA (Verilog, Basys 3)
- Tools: Logisim-evolution 3.9.0, Verilog (Icarus), Yosys/Vivado, Python
