# ESP32 UART Control System dengan GUI Python

Sistem komunikasi UART ESP32 dengan kontrol LED dan monitoring switch melalui GUI Python.

## 📋 Komponen Hardware

### ESP32 Development Board
- VCC → 5V
- GND → GND

### 2 LED (dengan resistor 220Ω)
- LED1 Anode → Resistor → GPIO 25
- LED1 Cathode → GND
- LED2 Anode → Resistor → GPIO 26
- LED2 Cathode → GND

### 2 Push Button
- SW1 → GPIO 32 (tanpa resistor eksternal, pakai pull-up internal)
- SW1 → GND
- SW2 → GPIO 33 (tanpa resistor eksternal, pakai pull-up internal)
- SW2 → GND

### Koneksi Laptop (Tanpa FTDI)
- Cukup sambungkan kabel USB data dari ESP32 ke laptop
- Pilih COM port ESP32 di GUI (contoh: COM17)

**Catatan:** Jangan sambungkan perangkat eksternal ke GPIO1/GPIO3 saat komunikasi GUI agar UART0 tetap stabil.

---

## 🔌 Diagram Koneksi

```
┌─────────────────────┐
│     ESP32 DevKit    │
│                     │
│  GPIO25 ──[220Ω]──● LED1 ──┐
│  GPIO26 ──[220Ω]──● LED2 ──┤
│  GPIO32 ────●──── SW1 ─────┼── GND
│  GPIO33 ────●──── SW2 ─────┘
│                     │
│  USB ───── COMxx ─────── Laptop
└─────────────────────┘
```

---

## 🛠️ Setup & Installation

### 1. Flash Program ke ESP32

1. Buka project di VS Code / PlatformIO
2. Connect ESP32 via USB
3. Upload dengan PlatformIO:
   ```bash
   platformio run --target upload
   ```
4. Monitor serial output:
   ```bash
   platformio device monitor --baud 115200
   ```

### 2. Setup Python GUI

#### Install dependencies:
```bash
pip install pyserial
# atau jika menggunakan conda:
# conda install pyserial
```

#### Run GUI:
```bash
python gui_python/esp32_controller.py
```

---

## 📡 Protokol Komunikasi

### Commands dari Laptop → ESP32:
```
LED1_ON     : Nyalakan LED 1
LED1_OFF    : Matikan LED 1
LED2_ON     : Nyalakan LED 2
LED2_OFF    : Matikan LED 2
STATUS      : Request status
```

### Response dari ESP32 → Laptop:
```
STATUS:LED1=0/1,LED2=0/1,SW1=0/1,SW2=0/1

Contoh:
STATUS:LED1=1,LED2=0,SW1=0,SW2=1
│      │    │    │    │    │    │
│      │    │    │    │    │    └─ Switch 2 pressed (1)
│      │    │    │    │    └─ Switch 1 released (0)
│      │    │    │    └─ LED2 OFF (0)
│      │    │    └─ LED1 ON (1)
│      └─ Status format
```

**Catatan:** 
- GPIO32/33 pakai pull-up internal, jadi wiring tombol cukup GPIO ke switch lalu ke GND
- LED ON/OFF = HIGH/LOW
- LED dan Switch status di-update setiap 100ms

---

## 🖥️ Fitur GUI Python

✅ **Connection Control**
- Set Port (e.g., COM13, /dev/ttyUSB0)
- Set Baudrate (default: 115200)
- Connect/Disconnect button
- Status indicator

✅ **LED Control**
- 2 tombol ON/OFF untuk setiap LED
- Visual indicator (green=ON, red=OFF)

✅ **Switch Monitoring**
- Real-time status monitoring
- Visual indicator + text status
- Auto-update setiap 100ms

✅ **Serial Log**
- Menampilkan semua komunikasi
- Format: `→` (send), `←` (receive)

---

## 🐛 Troubleshooting

### Error: "Serial port not found"
- ✅ Check Device Manager → Ports (COM & LPT)
- ✅ Install CH340/FTDI drivers jika perlu
- ✅ Verify port number (COM3, COM13, etc.)

### Error: "Write timeout"
- ✅ Press BOOT + EN untuk reset ESP32 ke bootloader mode
- ✅ Check USB cable (gunakan kabel data, bukan charge only)
- ✅ Try baudrate berbeda jika perlu

### Error Upload: "Invalid head of packet (0x00)" atau "No serial data received"
- ✅ Tutup semua aplikasi yang memakai COM17 (Serial Monitor, GUI Python, Arduino Serial Plotter, dll)
- ✅ Cabut-pasang USB ESP32, lalu pastikan port tetap `COM17`
- ✅ Jalankan upload, lalu lakukan urutan manual bootloader ini:
   1. Tekan dan tahan tombol `BOOT`
   2. Tekan dan lepas tombol `EN` (reset)
   3. Lepas tombol `BOOT` saat log upload menampilkan `Connecting...`
- ✅ Jika masih gagal, coba ganti kabel USB dan pindah port USB laptop
- ✅ Pastikan tidak ada perangkat lain terhubung ke GPIO1 (TX0) dan GPIO3 (RX0) saat upload

### Error Upload: "Could not open COM17" / "Access is denied"
- ✅ Artinya port sedang dipakai proses lain
- ✅ Klik tombol **Disconnect** dulu jika GUI Python sedang aktif
- ✅ Tutup Serial Monitor PlatformIO/Arduino yang masih terbuka
- ✅ Jika perlu, unplug lalu plug lagi kabel USB ESP32
- ✅ Coba upload ulang setelah port bebas

### Error Upload Persisten: "Wrong boot mode (0x13)" / "No serial data received"
- ✅ Lepas dulu semua kabel eksternal dari pin ESP32 (sisakan USB saja)
- ✅ Paksa download mode dengan jumper: `GPIO0` ke `GND`
- ✅ Tekan tombol `EN` sekali (reset)
- ✅ Jalankan upload (`platformio run --target upload`)
- ✅ Setelah proses mulai `Writing at ...`, lepas jumper `GPIO0` dari `GND`
- ✅ Jika tetap gagal, besar kemungkinan tombol BOOT/EN atau rangkaian auto-reset pada board bermasalah

### Switch tidak berrespons
- ✅ Verify GPIO pins dan pull-up resistor
- ✅ Check koneksi ke GND saat ditekan

### LED tidak menyala
- ✅ Check resistor 220Ω dalam kondisi baik
- ✅ Verify GPIO pins terhubung ke anode LED
- ✅ LSB LED (shorter leg) ke GND

---

## 📚 Pinout Reference ESP32 DevKit

```
D35 GND TX0  RX0  D4  D16 D17 D18 D19 D23 D5
D34 VIN D25 D26  D27 D14 D12 D13 D9  D10 D11

GND 3V3 EN  D36 D39 D34 D35 D32 D33 D25 D26
GND 5V  D23 D19 D18 D17 D16 D4  D0  D2  D15
```

---

## 📝 Notes

- Baudrate: 115200 bps
- Format: UART, 8 data bits, 1 stop bit, No parity
- Delay after command: minimal (respons langsung)
- Status update: 100ms interval

---

**Created:** 2026-03-09  
**Version:** 1.0
