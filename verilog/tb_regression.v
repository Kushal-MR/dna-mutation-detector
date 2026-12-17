// Regression testbench: 8 demo patients + 450 single-base changes + random two-copy genotypes.
// Each case is written into patient slot 0 of the DNA memories, the machine is run from
// Start to REPORT, and every result is compared with the golden model (gen_vectors.py).
`timescale 1ns/1ps
`include "ncases.vh"
module tb_regression;
    reg clk = 0, start = 0, reset = 0; reg [2:0] patient = 0;
    wire [2:0] state; wire [5:0] n, f1, c1, f2, c2; wire [1:0] w1, w2;
    wire d1, d2, normal, carrier, affected, show;
    dna_detector dut (clk, 1'b1, start, reset, patient, state, n, f1, c1, f2, c2, w1, w2, d1, d2, normal, carrier, affected, show);
    always #5 clk = ~clk;
    reg [1:0]  dna [0:`NCASES*330-1];
    reg [15:0] ex  [0:`NCASES*11-1];
    integer k, i, clocks, errors = 0, base;
    initial begin
        $readmemh("cases_dna.hex", dna); $readmemh("cases_exp.hex", ex);
        for (k = 0; k < `NCASES; k = k + 1) begin
            for (i = 0; i < 165; i = i + 1) begin
                dut.rom_c1[i] = dna[k*330 + i]; dut.rom_c2[i] = dna[k*330 + 165 + i];
            end
            @(negedge clk) start = 1; @(negedge clk) start = 0; clocks = 1;
            while (!show) begin @(negedge clk); clocks = clocks + 1; end
            base = k * 11;
            if (clocks !== ex[base] || n !== ex[base+1] || f1 !== ex[base+2] || c1 !== ex[base+3] || w1 !== ex[base+4] ||
                f2 !== ex[base+5] || c2 !== ex[base+6] || w2 !== ex[base+7] || {affected, carrier, normal} !== ex[base+8] ||
                d1 !== ex[base+9] || d2 !== ex[base+10]) begin
                errors = errors + 1;
                if (errors < 10) $display("MISMATCH case %0d: clocks %0d/%0d N %0d/%0d geno %b/%0h", k, clocks, ex[base], n, ex[base+1],
                                          {affected, carrier, normal}, ex[base+8]);
            end
            @(negedge clk) reset = 1; @(negedge clk) reset = 0;    // REPORT -> IDLE
            if (state !== 3'b000) begin errors = errors + 1; $display("reset failed in case %0d", k); end
        end
        $display("Regression: %0d cases, %0d mismatches", `NCASES, errors);
        $finish;
    end
endmodule
