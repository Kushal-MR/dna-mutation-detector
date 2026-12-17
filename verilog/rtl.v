// ============================================================================
// Digital Logic DNA Mutation Detector (HBB gene) - Verilog RTL
// Mirrors the Logisim design block for block: same state codes, same next-state
// equations, same strobes.  Base code: A=00 C=01 G=10 T=11.
// ============================================================================
`timescale 1ns/1ps

// ---------------- Control FSM (Moore) ----------------
// IDLE 000, SEARCH 001, READ 010, STOP_FOUND 011, REPORT 100, others -> IDLE
module control_fsm (
    input  wire clk, ce, s, a, e, r,
    output wire [2:0] q,
    output wire clr, search, shift, classify, latch, show
);
    reg q2 = 1'b0, q1 = 1'b0, q0 = 1'b0;
    assign q = {q2, q1, q0};
    // state decoders (straight from flip-flop outputs, so glitch free)
    assign clr      = ~q2 & ~q1 & ~q0;
    assign search   = ~q2 & ~q1 &  q0;
    assign classify = ~q2 &  q1 & ~q0;
    assign latch    = ~q2 &  q1 &  q0;
    assign show     =  q2 & ~q1 & ~q0;
    assign shift    = search | classify;
    // next-state equations from the K-maps
    wire d2 = latch | (show & ~r);                       // Q2'Q1Q0 + Q2Q1'Q0'R'
    wire d1 = (search & a) | classify;                   // Q2'Q1'Q0A + Q2'Q1Q0'
    wire d0 = (clr & s) | (search & ~a) | (classify & e);// Q2'Q1'Q0'S + Q2'Q1'Q0A' + Q2'Q1Q0'E
    always @(posedge clk) if (ce) begin q2 <= d2; q1 <= d1; q0 <= d0; end
endmodule

// ---------------- Mod-3 base counter ----------------
module mod3_counter (input wire clk, ce, read, load, output reg q1 = 1'b0, output reg q0 = 1'b0);
    always @(posedge clk) if (ce) begin
        q1 <= read & ~q1 & q0;
        q0 <= (read & ~q1 & ~q0) | load;
    end
endmodule

// ---------------- generic enable register with synchronous-style clear ----------------
// (Logisim's register clear is asynchronous; CLR is a decoded state output that is
//  high for the whole IDLE state, so a clear on the clock edge gives the same result.)
module en_reg #(parameter W = 1) (input wire clk, ce, clr, en, input wire [W-1:0] d, output reg [W-1:0] q = 0);
    always @(posedge clk) if (ce) begin if (clr) q <= 0; else if (en) q <= d; end
endmodule

// ---------------- 3-stage 2-bit shift register ----------------
module triplet_register (input wire clk, ce, clr, en, input wire [1:0] base, output wire [5:0] triplet);
    wire [1:0] b3, b2, b1;
    en_reg #(2) newest (clk, ce, clr, en, base, b3);
    en_reg #(2) middle (clk, ce, clr, en, b3,   b2);
    en_reg #(2) oldest (clk, ce, clr, en, b2,   b1);
    assign triplet = {b1, b2, b3};          // first base in the top bits
endmodule

// ---------------- genetic code ROM: codon -> amino acid 0..19, STOP = 31 ----------------
module genetic_code (input wire [5:0] codon, output reg [4:0] aa);
    always @* begin
        case (codon)
`include "genetic_code.vh"
            default: aa = 5'd0;
        endcase
    end
endmodule

// ---------------- classifier ----------------
// CLASS: 00 NORMAL, 01 SILENT, 10 MISSENSE, 11 NONSENSE
module classifier (input wire [5:0] ref_c, pat_c, output wire [1:0] cls, output wire ns);
    wire [4:0] ra, pa;
    genetic_code g_ref (ref_c, ra);
    genetic_code g_pat (pat_c, pa);
    wire ce = (ref_c == pat_c), ae = (ra == pa), ps = (pa == 5'd31), rs = (ra == 5'd31);
    assign cls[1] = ~ce & ~ae;
    assign cls[0] = ~ce & (ae | (ps & ~rs));
    assign ns     = cls[1] & cls[0];
endmodule

// ---------------- strobe logic ----------------
module strobe_logic (
    input  wire search, read, atg, q1, q0, term1, term2, input wire [5:0] n,
    output wire load, inc, rec, e
);
    assign load = search & atg;
    assign inc  = read & q1 & ~q0;
    assign rec  = read & ~q1 & ~q0;
    assign e    = rec & ((n == 6'd50) | (term1 & term2));
endmodule

// ---------------- mutation recorder (one per copy) ----------------
module mutation_recorder (
    input  wire clk, ce, clr, rec, ns, input wire [1:0] cls, input wire [5:0] n,
    output wire [5:0] first, count, output wire [1:0] worst, output wire harm, done, term
);
    wire reca     = rec & ~done;                 // stop recording after this copy's own STOP
    wire count_en = reca & (cls != 2'b00);
    wire first_en = count_en & (count == 6'd0);
    wire worst_en = reca & (cls > worst);
    en_reg #(6) r_count (clk, ce, clr, count_en, count + 6'd1, count);
    en_reg #(6) r_first (clk, ce, clr, first_en, n, first);
    en_reg #(2) r_worst (clk, ce, clr, worst_en, cls, worst);
    en_reg #(1) r_done  (clk, ce, clr, reca & ns, 1'b1, done);
    assign harm = worst[1];
    assign term = done | ns;
endmodule

// ---------------- genotype decoder ----------------
module genotype_decoder (input wire h1, h2, show, output wire normal, carrier, affected);
    assign normal   = ~h1 & ~h2 & show;
    assign carrier  = (h1 ^ h2) & show;
    assign affected =  h1 &  h2 & show;
endmodule

// ---------------- top level ----------------
module dna_detector #(parameter REF_HEX = "ref.hex", C1_HEX = "copy1.hex", C2_HEX = "copy2.hex") (
    input  wire clk, ce, start, reset, input wire [2:0] patient,
    output wire [2:0] state,
    output wire [5:0] n, first1, count1, first2, count2,
    output wire [1:0] worst1, worst2,
    output wire done1, done2, normal, carrier, affected, show
);
    reg [1:0] rom_ref [0:255];
    reg [1:0] rom_c1  [0:2047];
    reg [1:0] rom_c2  [0:2047];
    initial begin $readmemh(REF_HEX, rom_ref); $readmemh(C1_HEX, rom_c1); $readmemh(C2_HEX, rom_c2); end

    wire clr, search, shift, read, latch, atg, load, inc, rec, e, m1, m0;
    wire ns1, ns2, term1, term2, harm1, harm2;
    wire [7:0] addr;
    wire [5:0] t_ref, t1, t2;
    wire [1:0] cls1, cls2;
    // DNA memories (asynchronous read, as in the Logisim ROM)
    wire [1:0] b_ref = rom_ref[addr];
    wire [1:0] b1    = rom_c1[{patient, addr}];
    wire [1:0] b2    = rom_c2[{patient, addr}];

    control_fsm fsm (.clk(clk), .ce(ce), .s(start), .a(atg), .e(e), .r(reset), .q(state), .clr(clr), .search(search),
                     .shift(shift), .classify(read), .latch(latch), .show(show));
    en_reg #(8) address_counter (clk, ce, clr, shift, addr + 8'd1, addr);
    triplet_register tr_ref (clk, ce, clr, shift, b_ref, t_ref);
    triplet_register tr_1   (clk, ce, clr, shift, b1, t1);
    triplet_register tr_2   (clk, ce, clr, shift, b2, t2);
    assign atg = (t_ref == 6'b001110);
    mod3_counter mod3 (.clk(clk), .ce(ce), .read(read), .load(load), .q1(m1), .q0(m0));
    en_reg #(6) codon_counter (clk, ce, clr, inc, n + 6'd1, n);
    strobe_logic strobe (.search(search), .read(read), .atg(atg), .q1(m1), .q0(m0), .term1(term1), .term2(term2),
                         .n(n), .load(load), .inc(inc), .rec(rec), .e(e));
    classifier cl1 (t_ref, t1, cls1, ns1);
    classifier cl2 (t_ref, t2, cls2, ns2);
    mutation_recorder rec1 (clk, ce, clr, rec, ns1, cls1, n, first1, count1, worst1, harm1, done1, term1);
    mutation_recorder rec2 (clk, ce, clr, rec, ns2, cls2, n, first2, count2, worst2, harm2, done2, term2);
    genotype_decoder geno (harm1, harm2, show, normal, carrier, affected);
endmodule
