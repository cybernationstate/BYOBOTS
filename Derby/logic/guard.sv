// P1A. Observation only. An independent hard circuit must isolate motive power.
`default_nettype none
module guard #(parameter integer TIMEOUT=600000) (
  input wire clk, reset_ok, loop_ok, undocked, heartbeat, request, clear_fault,
  output wire permit, fault
);
  localparam integer W = $clog2(TIMEOUT+1);
  localparam [W-1:0] LAST = W'(TIMEOUT-1);
  wire [5:0] pins = {clear_fault,request,heartbeat,undocked,loop_ok,reset_ok};
  (* async_reg = "true" *) reg [5:0] meta=0, sync=0;
  reg old_hb=0, old_clear=0, trip=1, fresh=0;
  reg [W-1:0] age=0;
  wire healthy = &sync[2:0];
  wire clear_event=sync[5] && !old_clear && !sync[4];
  wire beat=sync[3]!=old_hb;
  always @(posedge clk) begin
    meta<=pins;
    sync<=meta;
    old_hb<=sync[3];
    old_clear<=sync[5];
    if(!healthy) begin trip<=1; fresh<=0; age<=0; end
    else if(trip) begin
      if(clear_event) trip<=0;
      fresh<=0; age<=0;
    end else if(beat) begin fresh<=1; age<=0; end
    else if(age>=LAST) begin trip<=1; fresh<=0; age<=0; end
    else age<=age+1'b1;
  end
  assign fault=trip || !healthy || !(&pins[2:0]);
  assign permit=(!fault) && fresh && sync[4] && request;
`ifdef FORMAL
  reg past_valid=0;
  always @(posedge clk) begin
    past_valid<=1;
    assert(!permit || (request && loop_ok && reset_ok && undocked && healthy && fresh && !fault && !trip && sync[4]));
    assert(!(trip && fresh));
    assert(age<=LAST);
    if(past_valid) begin
      if(!$past(healthy)) assert(trip && !fresh);
      if($past(trip && !clear_event)) assert(trip);
      if($past(!trip && !beat && age>=LAST)) assert(trip && !fresh);
      if($past(healthy && !trip && beat)) assert(!trip && fresh && age==0);
      if($past(healthy && !trip && !beat && age<LAST)) assert(age==$past(age)+1'b1);
      if($past(trip)) assert(!fresh);
    end
  end
`endif
endmodule
`default_nettype wire
