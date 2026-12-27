// SAMD21 Nano 33 IoT. D2/3 are guard inputs only. No motor or relay writes.
#include "link.h"
byobots::Link linkState;
void setup(){
 pinMode(2,OUTPUT);pinMode(3,OUTPUT);digitalWrite(2,LOW);digitalWrite(3,LOW);
 for(int i=4;i<=8;i++)pinMode(i,INPUT);
 pinMode(LED_BUILTIN,OUTPUT);Serial.begin(115200);
}
void loop(){
 bool ok=digitalRead(6)&&digitalRead(7)&&digitalRead(8);
 uint32_t now=millis();
 linkState.tick(now,ok);
 for(int n=0;n<28 && Serial.available();n++){
  int v=Serial.read();if(v>=0)linkState.byte(uint8_t(v),now,ok);
 }
 digitalWrite(2,linkState.heartbeat?HIGH:LOW);
 digitalWrite(3,linkState.live&&ok&&!digitalRead(5)?HIGH:LOW);
 digitalWrite(LED_BUILTIN,linkState.live&&ok&&digitalRead(4)&&!digitalRead(5)?HIGH:LOW);
}
