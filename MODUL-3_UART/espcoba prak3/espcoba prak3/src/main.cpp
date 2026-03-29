#include <Arduino.h>

HardwareSerial STM(2); // UART2

void setup() {
  Serial.begin(115200);                          // USB ke laptop
  STM.begin(115200, SERIAL_8N1, 16, 17);        // RX=16, TX=17 ke STM32
}

void loop() {
  while (Serial.available()) {
    STM.write(Serial.read());    // Laptop -> STM32
  }
  while (STM.available()) {
    Serial.write(STM.read());    // STM32 -> Laptop
  }
}