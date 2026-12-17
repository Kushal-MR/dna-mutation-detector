module tb_bcd; reg [15:0] sw = 0; wire [15:0] led; wire [6:0] seg; wire dp; wire [3:0] an; integer v, bad = 0;
basys3_top u (1'b0, 1'b0, 1'b0, sw, led, seg, dp, an);
initial begin for (v = 0; v < 64; v = v + 1) if (u.bcd(v) !== {4'(v/10), 4'(v%10)}) bad = bad + 1; $display("bcd mismatches %0d", bad); end
endmodule
