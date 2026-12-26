#include "Vguard.h"
#include <cstdio>
#include <random>
#include <cstdint>
#include <stdexcept>
// Independent integer deadline model. Capture inputs through a two-cycle queue.
int main(){
 Vguard d;
 uint32_t previous=0, q1=0, q2=0; int cycle=0,expires=-1,hits=0;
 enum State{locked,waiting,running} state=locked;
 auto step=[&](uint32_t p){
    d.reset_ok=p&1; d.loop_ok=(p>>1)&1; d.undocked=(p>>2)&1;
    d.heartbeat=(p>>3)&1; d.request=(p>>4)&1; d.clear_fault=(p>>5)&1;
    d.clk=0; d.eval(); d.clk=1; d.eval();
    auto t=q2; ++cycle;
    if((t&7)!=7) state=locked;
    else if(state==locked){
      if((t&48)==32 && !(previous&32)){state=waiting;expires=cycle+600000;}
    } else if((t^previous)&8){state=running;expires=cycle+600000;}
    else if(cycle>=expires) state=locked;
    previous=t; q2=q1; q1=p;
    bool f=state==locked || (q2&7)!=7 || (p&7)!=7;
    bool allow=!f && state==running && (p&q2&16);
    if(d.permit!=allow||d.fault!=f) throw std::runtime_error("cycle mismatch at "+std::to_string(cycle));
    hits+=allow;
 };
 auto hold=[&](unsigned v,int n){while(n--)step(v);};
 hold(7,5); hold(39,4); hold(7,3); hold(31,600003);
 if(!d.fault || d.permit) return 1;
 hold(23,8); hold(55,4); if(!d.fault)return 2;
 hold(7,6);hold(39,4);hold(31,8);if(!d.permit)return 3;
 step(29);if(d.permit)return 4;
 std::mt19937 gen(27001); for(int i=0;i<50000;++i)hold(gen()%64,1+gen()%11);
 std::printf("PASS %d cycles, %d permits. Deadline, veto, rearm, randomized traces.\n",cycle,hits);
 return hits<599990;
}
