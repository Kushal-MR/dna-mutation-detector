// ============================================================================
// Optional FPGA wrapper for the Digilent Basys 3 (Artix-7 XC7A35T).
// If your lab kit is a different board, keep dna_detector and change only this file
// and the .xdc pin list.
//   SW2..SW0  patient 0..7          SW15  slow mode (4 steps per second) / full speed
//   SW4..SW3  display: 00 patient + codon reached, 01 copy 1 first + count, 10 copy 2 first + count
//   BTNC      Start                 BTNU  Reset
//   LED4..0   IDLE SEARCH READ STOP_FOUND REPORT
//   LED7..5   copy 1 SILENT MISSENSE NONSENSE      LED10..8  copy 2 SILENT MISSENSE NONSENSE
//   LED11/12  copy 1 / copy 2 stopped early       LED13/14/15  NORMAL / CARRIER / AFFECTED
// ============================================================================
module basys3_top (
    input  wire clk, btnC, btnU, input wire [15:0] sw,
    output wire [15:0] led, output reg [6:0] seg, output wire dp, output reg [3:0] an
);
    // clock enable: every clock at full speed, or 4 Hz in slow mode
    reg [24:0] div = 0;
    always @(posedge clk) div <= (div == 25'd24_999_999) ? 25'd0 : div + 25'd1;
    wire ce = sw[15] ? (div == 25'd0) : 1'b1;
    // two-flop synchronisers for the buttons
    reg [1:0] s_sync = 0, r_sync = 0;
    always @(posedge clk) begin s_sync <= {s_sync[0], btnC}; r_sync <= {r_sync[0], btnU}; end

    wire [2:0] state; wire [5:0] n, f1, c1, f2, c2; wire [1:0] w1, w2;
    wire d1, d2, normal, carrier, affected, show;
    dna_detector core (clk, ce, s_sync[1], r_sync[1], sw[2:0], state, n, f1, c1, f2, c2, w1, w2,
                       d1, d2, normal, carrier, affected, show);
    assign led[4:0]   = {show, state == 3'd3, state == 3'd2, state == 3'd1, state == 3'd0};
    assign led[7:5]   = {w1 == 2'd3, w1 == 2'd2, w1 == 2'd1};
    assign led[10:8]  = {w2 == 2'd3, w2 == 2'd2, w2 == 2'd1};
    assign led[12:11] = {d2, d1};
    assign led[15:13] = {affected, carrier, normal};

    // 4-digit display: two 2-digit decimal numbers
    reg [5:0] left, right;
    always @* case (sw[4:3])
        2'b01:   begin left = f1; right = c1; end
        2'b10:   begin left = f2; right = c2; end
        default: begin left = {3'b000, sw[2:0]}; right = n; end
    endcase
    // 0..63 to two BCD digits with small comparisons (no divider)
    function [7:0] bcd(input [5:0] v);
        reg [3:0] t; reg [6:0] r;
        begin
            t = (v >= 6'd60) ? 4'd6 : (v >= 6'd50) ? 4'd5 : (v >= 6'd40) ? 4'd4 :
                (v >= 6'd30) ? 4'd3 : (v >= 6'd20) ? 4'd2 : (v >= 6'd10) ? 4'd1 : 4'd0;
            r = {1'b0, v} - {t, 3'b000} - {2'b00, t, 1'b0};     // v - 10t
            bcd = {t, r[3:0]};
        end
    endfunction
    wire [7:0] lb = bcd(left), rb = bcd(right);
    wire [3:0] dig [0:3];
    assign dig[3] = lb[7:4]; assign dig[2] = lb[3:0];
    assign dig[1] = rb[7:4]; assign dig[0] = rb[3:0];
    reg [16:0] scan = 0;
    always @(posedge clk) scan <= scan + 17'd1;
    wire [1:0] pos = scan[16:15];                 // about 760 Hz per digit
    always @* begin
        an = ~(4'b0001 << pos);
        case (dig[pos])                           // segments g..a, active low
            4'd0: seg = 7'b1000000; 4'd1: seg = 7'b1111001; 4'd2: seg = 7'b0100100; 4'd3: seg = 7'b0110000;
            4'd4: seg = 7'b0011001; 4'd5: seg = 7'b0010010; 4'd6: seg = 7'b0000010; 4'd7: seg = 7'b1111000;
            4'd8: seg = 7'b0000000; 4'd9: seg = 7'b0010000; default: seg = 7'b1111111;
        endcase
    end
    assign dp = 1'b1;
endmodule
