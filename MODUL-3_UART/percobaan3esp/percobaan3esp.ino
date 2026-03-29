#include <Arduino.h>
#include "driver/uart.h"

HardwareSerial STM(2); // UART2

static const int ONE_WIRE_PIN = 17; // Jalur data tunggal ke STM32 PA9

void setup() {
  Serial.begin(115200); // USB ke laptop (GUI)
  STM.begin(115200, SERIAL_8N1, ONE_WIRE_PIN, ONE_WIRE_PIN);

  // Aktifkan mode half-duplex UART2 (ESP32 IDF driver)
  uart_set_mode(UART_NUM_2, UART_MODE_UART_HALF_DUPLEX);

  delay(300);
  Serial.println("ESP32 Half-Duplex Bridge Ready");
}

void loop() {
  // Laptop -> STM32
  while (Serial.available()) {
    STM.write((uint8_t)Serial.read());
  }

  // STM32 -> Laptop
  while (STM.available()) {
    Serial.write((uint8_t)STM.read());
  }
}