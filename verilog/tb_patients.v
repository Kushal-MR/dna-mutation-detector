// Demo testbench: runs the 8 stored patients and prints the result panel; dumps a waveform.
`timescale 1ns/1ps
module tb_patients;
    reg clk = 0, start = 0, reset = 0; reg [2:0] patient = 0;
    wire [2:0] state; wire [5:0] n, f1, c1, f2, c2; wire [1:0] w1, w2;
    wire d1, d2, normal, carrier, affected, show;
    dna_detector dut (clk, 1'b1, start, reset, patient, state, n, f1, c1, f2, c2, w1, w2, d1, d2, normal, carrier, affected, show);
    always #5 clk = ~clk;     // 100 MHz in simulation time
    integer p, clocks;
    function [63:0] cname(input [1:0] c);
        cname = c == 0 ? "NORMAL  " : c == 1 ? "SILENT  " : c == 2 ? "MISSENSE" : "NONSENSE";
    endfunction
    initial begin
        $dumpfile("patients.vcd"); $dumpvars(0, tb_patients);
        $display("pat clocks N  | copy1 first count worst    stop | copy2 first count worst    stop | genotype");
        for (p = 0; p < 8; p = p + 1) begin
            patient = p;
            @(negedge clk) start = 1; @(negedge clk) start = 0; clocks = 1;
            while (!show) begin @(negedge clk); clocks = clocks + 1; end
            $display("%0d   %3d   %2d |       %2d    %2d   %s %0d    |       %2d    %2d   %s %0d    | %s", p, clocks, n,
                     f1, c1, cname(w1), d1, f2, c2, cname(w2), d2,
                     affected ? "AFFECTED" : carrier ? "CARRIER" : normal ? "NORMAL" : "?");
            @(negedge clk) reset = 1; @(negedge clk) reset = 0;
        end
        $finish;
    end
endmodule
