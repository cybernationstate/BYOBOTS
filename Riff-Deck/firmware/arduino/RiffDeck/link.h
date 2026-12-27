#pragma once
#include <stdint.h>
namespace byobots {
// Bytes: start, wrapping sequence, 0=stop / 1=preview, L+50, R+50, light, CRC8.
inline uint8_t crc8(const uint8_t* p,unsigned n) {
 uint8_t r=0; while(n--){ r^=*p++; for(unsigned b=0;b<8;b++)r=(r&128)?(r<<1)^7:r<<1; }return r;
}
struct Link {
 uint8_t seq=0, b[7]={}, n=0;
 uint32_t stamp=0, partial=0;
 int16_t left=0,right=0;
 bool live=false,have=false,heartbeat=false;
 void stop(){ live=false; left=right=0; }
 void tick(uint32_t ms,bool ok){
   if(n && uint32_t(ms-partial)>=15){n=0;stop();}
   if(!ok || uint32_t(ms-stamp)>=100){stop();have=false;}
 }
 bool byte(uint8_t x,uint32_t ms,bool ok){
   tick(ms,ok);
   if(!n){ if(x!=0xA5){stop();return false;} partial=ms; }
   b[n++]=x;if(n!=7)return false;n=0;
   if(!ok||b[6]!=crc8(b,6)||b[2]>1||b[3]>100||b[4]>100||b[5]>100){stop();return false;}
   const uint8_t step=b[1]-seq;
   if(have && (step==0||step>127)){stop();return false;}
   stamp=ms;seq=b[1];have=true;heartbeat=!heartbeat;
   if(b[2]==0){stop();return true;}
   left=int(b[3])-50;right=int(b[4])-50;live=true;return true;
 }
};
}
