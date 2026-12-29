# Demo and explanation guide (read this before the viva)

## 1. What the project does, in one breath

We store a healthy piece of the HBB gene and a patient's two copies of it in memory.
The circuit reads all three side by side, three letters (one **codon**) at a time,
and asks for every codon: *is the patient's codon different, and does the change matter?*
At the end it says **NORMAL**, **CARRIER** or **AFFECTED**.

Why it works on two diseases: sickle cell is a **missense** change at codon 6 (GAG to GTG,
wrong amino acid). Beta-thalassaemia here is a **nonsense** change at codon 15 (TGG to TAG,
an early STOP). The circuit spots both kinds.

## 2. Running the demo (about 1 minute per patient)

Open `logisim/DNA_Detector.circ`. You land on the **front panel** (sheet `DNA_Detector`).

| Step | Do this | You should see |
|---|---|---|
| Once | **Simulate > Auto-Tick Frequency > 64 Hz**, then **Ctrl+K** | CLK starts blinking. (Logisim 3.7 starts at 1 Hz; at 1 Hz Start seems to do nothing.) |
| 1 | Pick the **hand tool** (top-left). Click the bits of **PATIENT** to set a number, e.g. `011` = 3 | The *Patient* display shows the number |
| 2 | Click **Start** | Yellow lights go SEARCH, then READ. *Codon reached* counts 1 to 50 |
| 3 | Wait about 5 s until **REPORT (done)** lights | Each gene copy shows its result, and one VERDICT light is on |
| 4 | Next patient: click **Reset**, then go back to step 1 | Everything goes back to 0, IDLE lit |

Tip: Start and Reset are push buttons, so the clock has to be running (step "Once") when you click them.

### Showing the website first
1. Double-click `web/live/start-live.bat` before the evaluators arrive and check that the badge says "Live: Logisim". Press Full screen.
2. Pick patient 3 and press Scan. It pauses by itself at codon 6, where GAG became GTG. Point at the red codon, then at the red classifier boxes in the circuit below.
3. At AFFECTED, point at the two harmful copies and the sickled cells (an illustration, not measured data).
4. Open the Waveform tab and step with the arrow keys to show REC pulsing once every 3 clocks.
5. Pick patient 0 and let an evaluator click any DNA letter, then scan it.
6. Open `logisim/DNA_Detector.circ` in Logisim and run the same patient to show the circuit itself.

If they ask whether it is a recording: no. In live mode Logisim runs the circuit for the chosen patient, and Scan plays that run back slowly.

### What each patient should show (checked in Logisim and by the test program)

| PATIENT | Who | Copy 1 | Copy 2 | VERDICT |
|---|---|---|---|---|
| 0 `000` | Healthy | no change | no change | NORMAL |
| 1 `001` | Silent change, 1 copy | codon 6, Silent | no change | NORMAL |
| 2 `010` | Sickle cell trait (AS) | codon 6, Missense, HARMFUL | no change | CARRIER |
| 3 `011` | Sickle cell disease (SS) | codon 6, Missense, HARMFUL | codon 6, Missense, HARMFUL | AFFECTED |
| 4 `100` | Beta-thal trait | codon 15, Nonsense, Stopped early | no change | CARRIER |
| 5 `101` | Beta-thal major | codon 15, Nonsense, Stopped early | same | AFFECTED (stops at codon 15, faster) |
| 6 `110` | Sickle / beta-thal | codon 6, Missense | codon 15, Nonsense | AFFECTED |
| 7 `111` | HbE / beta-thal | codon 15, Nonsense | codon 26, Missense | AFFECTED |

Good demo order: **0, 1, 2, 3, then 5**. It shows normal, then "a change that doesn't matter",
then carrier, then affected, then the early stop.

## 3. Explaining the front panel (point at the screen left to right)

- **Controls (left):** CLK is the clock. Start and Reset go to the controller. PATIENT picks one of 8 stored patients.
- **The chip (middle):** the whole detector is one sub-circuit, like an IC. Its outputs drive the panel.
- **Result panel (right):**
  - Yellow lights show which **state** the controller is in.
  - *First change* = codon number of the first difference. *Changes* = how many codons differ.
  - Silent / Missense / Nonsense = the worst kind of change found in that copy.
  - *Stopped early* = that copy hit a premature STOP codon, so reading it stopped there.
  - **HARMFUL** = missense or nonsense.
  - **VERDICT:** 0 harmful copies = NORMAL, 1 = CARRIER, 2 = AFFECTED.

## 4. Explaining the inside (right-click the chip > View Detector_Core)

The sheet reads **left to right in 5 stages**. Signals with the same name (tunnels) are connected.
Say one or two lines per stage:

1. **Read the DNA:** three ROMs hold the reference and the two patient copies, 2 bits per base
   (A=00, C=01, G=10, T=11). An **address counter** steps one base per clock.
2. **Make codons:** a 3-stage **shift register** per sequence always holds the last 3 bases.
   An **ATG detector** (6-bit comparator) finds the start codon. A **mod-3 counter** knows when a
   full codon has arrived, and a **codon counter N** numbers them 1 to 50.
3. **Control (FSM):** a 5-state Moore machine, IDLE > SEARCH > READ > STOP FOUND > REPORT,
   made of 3 D flip-flops and gates from K-maps. **Strobe logic** says when to record a codon
   and when to stop.
4. **Compare and record:** the **classifier** looks both codons up in a genetic-code ROM
   (codon to amino acid). Same codon = normal. Same amino acid = silent. Different amino acid = missense.
   Patient STOP = nonsense. The **recorder** stores the first change, the count, and the worst class.
5. **Decide and display:** the **genotype decoder** turns HARM1/HARM2 into NORMAL/CARRIER/AFFECTED
   (it's like XOR for carrier, AND for affected). Small ROMs convert binary to two decimal digits.

Double-click any block on that sheet (e.g. `Control_FSM`) to show its gates and equations.

## 5. Questions you'll probably get

- **Why mod-3?** A codon is 3 bases; the counter goes 00, 01, 10, 00 so we know when the 3rd base is in.
- **Why does patient 5 finish early?** Both copies hit STOP at codon 15. Nothing after that gets made
  into protein, so the machine stops: 3 x 15 + 18 = 63 clocks instead of 168.
- **Why is silent not harmful?** The codon changes but the amino acid doesn't, so the protein is the same.
- **What was the version 1 bug?** v1 stopped both copies at the first STOP in *either* copy, so in
  HbE/beta-thal (patient 7) it never saw copy 2's codon-26 change and said CARRIER. Now each copy has
  its own DONE flip-flop.
- **How do you know it's right?** A separate Python program reads the .circ file, simulates it clock by
  clock and compares it with an independent model: FSM 128/128, classifier 4,096/4,096, all 8 patients,
  450 single-letter changes and 5,000 random patients, 0 mismatches.

## 6. If something goes wrong in the demo

- **Start does nothing:** the clock isn't running or is at 1 Hz. Redo the "Once" step.
- **Values stuck from the last patient:** click Reset (clock running).
- **Can't click things:** you're on the arrow tool. Pick the hand tool.
- **Lost on the inside sheet:** double-click `DNA_Detector` in the left list to go back to the front panel.
