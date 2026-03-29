// ============================================================
// KONFIGURASI PIN ESP32 - DAPAT DISESUAIKAN SESUAI KEBUTUHAN
// ============================================================

/*
CURRENT PIN CONFIGURATION:
========================

LED Control:
  LED1 = GPIO 25 (warna hijau/merah - sesuai selera)
  LED2 = GPIO 26 (warna hijau/merah - sesuai selera)

Switch Input:
   SWITCH1 = GPIO 32 (tanpa resistor eksternal, pakai pull-up internal)
   SWITCH2 = GPIO 33 (tanpa resistor eksternal, pakai pull-up internal)

Serial UART (USB bawaan board):
   Komunikasi ke laptop lewat kabel USB data langsung
   UART0 internal: RX = GPIO3, TX = GPIO1 (tidak perlu wiring eksternal)
   Baudrate = 115200 bps

ALTERNATIF GPIO PINS (Jika pin di atas sudah digunakan):
==========================================================

GPIO yang bisa digunakan untuk LED (output):
  GPIO 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33

GPIO yang bisa digunakan untuk Switch (input):
  GPIO 0, 2, 4, 5, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33, 34, 35, 36, 37, 38, 39

HINDARI GPIO:
  GPIO 6, 7, 8, 9, 10, 11  (used for flash memory)
  GPIO 20, 24, 28, 29, 30, 31  (not available)

Catatan PWM: Semua GPIO bisa digunakan untuk analogWrite (PWM)

==========================================================
*/

// ============================================================
// HARDWARE SETUP NOTES
// ============================================================

/*
1. LED SETUP (Common Cathode)
   ──────────────────────────
   
   ┌─────────────────────────┐
   │   +5V (atau +3.3V)      │
   │                         │
   │    [220Ω Resistor]      │ (Current limiting)
   │          │              │
   │          ●─────────────●│ Anode
   │        LED (Longer leg) │
   │          │              │
   │        Cathode          │
   │        (Short leg)      │
   │          │              │
   │         GND             │
   └─────────────────────────┘

   Koneksi ke ESP32:
   ─────────────────
   LED1_PIN → Resistor → LED Anode (+)
   GND → LED Cathode (-)

   Untuk brightness control (PWM):
   Ubah: digitalWrite() → analogWrite(pin, 0-255)


2. PUSH BUTTON SETUP (Normally Open, Internal Pull-Up)
   ───────────────────────────────────────────
   
   GPIO Pin ●─────────[Switch]─────────● GND

   Koneksi ke ESP32:
   ─────────────────
   Switch (selain GND terminal) → GPIO Pin
   GND terminal → GND

   Logika:
   ─────
   Button released (open) → GPIO reads HIGH (pull-up internal)
   Button pressed (closed) → GPIO reads LOW (0V)
   
   Code:
   ─────
   if (digitalRead(SWITCH_PIN) == LOW) {
     // Button pressed
   }


3. USB LANGSUNG KE LAPTOP (tanpa FTDI)
   ─────────────────────────────────────
   
   Laptop USB Port  ───── Kabel USB data ───── ESP32 USB Port
   
   Catatan:
   - Jangan gunakan GPIO1/GPIO3 untuk perangkat lain saat komunikasi GUI
   - Pilih COM port ESP32 yang muncul di Device Manager/GUI


4. POWER SUPPLY
   ────────────
   Option 1: USB dari laptop (most common)
   - USB provides: 5V / 500mA - 3A
   - ESP32 internal regulator: 3.3V
   
   Option 2: External power supply
   - 5V / 1A minimum (untuk LED + switch + ESP32)
   - GND harus di-connect dengan ESP32
   
   Total Power Budget:
   - ESP32 CPU: ~80mA @ 240MHz
   - 1 LED (20mA @ 20mA max)
   - Voltage divider/Pull-up: ~1mA

   Total: ~150mA typical


5. BREADBOARD WIRING EXAMPLE
   ─────────────────────────
   
   ESP32               VCC (+3.3V)
   ─────────────────────────────────
   GPIO25 ───[220Ω]──── LED1 ─────┐
   GPIO26 ───[220Ω]──── LED2 ─────┤
   GPIO32 ────────● SW1 ─────────┼── GND
   GPIO33 ────────● SW2 ─────────┘


6. SERIAL MONITOR DEBUG
   ────────────────────
   
   Untuk testing sebelum upload ke ESP32:
   
   di main.cpp setup():
   ─────────────────────
   Serial.println("LED1_PIN: " + String(LED1_PIN));
   Serial.println("LED2_PIN: " + String(LED2_PIN));
   Serial.println("SWITCH1_PIN: " + String(SWITCH1_PIN));
   Serial.println("SWITCH2_PIN: " + String(SWITCH2_PIN));

*/

// ============================================================
// COMMAND FORMAT (untuk manual testing via Serial Monitor)
// ============================================================

/*
Format: COMMAND\n (newline required)

Commands:
─────────
01. LED1_ON      →  Response: ACK:LED1_ON
02. LED1_OFF     →  Response: ACK:LED1_OFF
03. LED2_ON      →  Response: ACK:LED2_ON
04. LED2_OFF     →  Response: ACK:LED2_OFF
05. STATUS       →  Response: STATUS:LED1=0,LED2=1,SW1=0,SW2=1

Status Format:
──────────────
STATUS:LED1=0/1,LED2=0/1,SW1=0/1,SW2=0/1

LED1 = 0 (OFF) / 1 (ON)
LED2 = 0 (OFF) / 1 (ON)
SW1  = 0 (Released) / 1 (Pressed)
SW2  = 0 (Released) / 1 (Pressed)

Example Test via Serial Monitor:
────────────────────────────────
You type:  LED1_ON
ESP32:     ACK:LED1_ON
           STATUS:LED1=1,LED2=0,SW1=0,SW2=0

You type:  LED2_ON
ESP32:     ACK:LED2_ON
           STATUS:LED1=1,LED2=1,SW1=0,SW2=0

(Press push button)
ESP32:     STATUS:LED1=1,LED2=1,SW1=1,SW2=0

*/

// ============================================================
// TROUBLESHOOTING CHECKLIST
// ============================================================

/*
❌ LED tidak menyala:
   ✓ Check polaritas LED (anode ke GPIO, cathode ke GND)
   ✓ Check resistor tidak terbakar/putus
   ✓ Check GPIO pin setting di code
   ✓ Test dengan digitalWrite di serial monitor

❌ Switch tidak terdeteksi:
   ✓ Check koneksi ke GPIO dan GND
   ✓ Check pull-up resistor 10kΩ installed
   ✓ Test dengan digitalRead di serial monitor
   ✓ Untuk GPIO32/33 gunakan pinMode(SWITCH_PIN, INPUT_PULLUP)

❌ Serial port error (Write timeout):
   ✓ Check USB cable (use data cable, not charge-only)
   ✓ Check driver installed (CH340 atau FTDI)
   ✓ Reset ESP32: hold BOOT, press EN, release BOOT
   ✓ Try different baudrate (115200 recommended)

❌ GUI tidak connect:
   ✓ Verify port name di Device Manager
   ✓ Verify baudrate matches code (115200)
   ✓ Check no other program using serial port
   ✓ Verify pyserial installed: pip list | grep serial

*/
