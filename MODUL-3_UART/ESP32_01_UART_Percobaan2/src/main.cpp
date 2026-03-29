#include <Arduino.h>

// ==================== PIN DEFINITIONS ====================
#define LED1_PIN    25
#define LED2_PIN    26
#define SWITCH1_PIN 32
#define SWITCH2_PIN 33

// ==================== VARIABLES ====================
bool led1_state = false;
bool led2_state = false;
bool sw1_pressed = false;
bool sw2_pressed = false;

bool sw1_last_raw = false;
bool sw2_last_raw = false;
unsigned long sw1_last_change_ms = 0;
unsigned long sw2_last_change_ms = 0;

unsigned long last_send = 0;
const unsigned long send_interval = 100;  // Send status every 100ms
const unsigned long debounce_ms = 30;

String rx_buffer;

// ==================== FUNCTION PROTOTYPES ====================
void processCommand(String cmd);
void sendStatus();
void handleSerialInput();
bool updateSwitchStates();

// ==================== SETUP ====================
void setup() {
    // Use ESP32 built-in USB-to-serial bridge (no external FTDI required).
    Serial.begin(115200);
    Serial.setTimeout(20);
    delay(1000);
    
    // Initialize LED pins
    pinMode(LED1_PIN, OUTPUT);
    pinMode(LED2_PIN, OUTPUT);
    digitalWrite(LED1_PIN, LOW);
    digitalWrite(LED2_PIN, LOW);
    
    // GPIO32/33 support internal pull-up, so push buttons can be wired directly to GND.
    pinMode(SWITCH1_PIN, INPUT_PULLUP);
    pinMode(SWITCH2_PIN, INPUT_PULLUP);

    sw1_pressed = digitalRead(SWITCH1_PIN) == LOW;
    sw2_pressed = digitalRead(SWITCH2_PIN) == LOW;
    sw1_last_raw = sw1_pressed;
    sw2_last_raw = sw2_pressed;
    
    Serial.println("=== ESP32 LED Control & Switch Monitor ===");
    Serial.println("Commands: LED1_ON, LED1_OFF, LED2_ON, LED2_OFF");
    Serial.println("Ready...\n");
}

// ==================== MAIN LOOP ====================
void loop() {
    // --- Receive commands from Serial ---
    handleSerialInput();

    // --- Debounced switch update ---
    bool switch_changed = updateSwitchStates();
    if (switch_changed) {
        sendStatus();
    }
    
    // --- Send switch status periodically ---
    if (millis() - last_send >= send_interval) {
        sendStatus();
        last_send = millis();
    }
}

// ==================== PROCESS COMMANDS ====================
void processCommand(String cmd) {
    if (cmd == "LED1_ON") {
        digitalWrite(LED1_PIN, HIGH);
        led1_state = true;
        Serial.println("ACK:LED1_ON");
    }
    else if (cmd == "LED1_OFF") {
        digitalWrite(LED1_PIN, LOW);
        led1_state = false;
        Serial.println("ACK:LED1_OFF");
    }
    else if (cmd == "LED2_ON") {
        digitalWrite(LED2_PIN, HIGH);
        led2_state = true;
        Serial.println("ACK:LED2_ON");
    }
    else if (cmd == "LED2_OFF") {
        digitalWrite(LED2_PIN, LOW);
        led2_state = false;
        Serial.println("ACK:LED2_OFF");
    }
    else if (cmd == "STATUS") {
        sendStatus();
    }
    else if (cmd.length() > 0) {
        Serial.println("ERROR:Unknown command");
    }

    // Send immediate feedback after valid LED command.
    if (cmd == "LED1_ON" || cmd == "LED1_OFF" || cmd == "LED2_ON" || cmd == "LED2_OFF") {
        sendStatus();
    }
}

void handleSerialInput() {
    while (Serial.available() > 0) {
        char c = static_cast<char>(Serial.read());

        if (c == '\r') {
            continue;
        }

        if (c == '\n') {
            rx_buffer.trim();
            if (rx_buffer.length() > 0) {
                processCommand(rx_buffer);
            }
            rx_buffer = "";
            continue;
        }

        if (rx_buffer.length() < 64) {
            rx_buffer += c;
        }
    }
}

bool updateSwitchStates() {
    bool changed = false;
    unsigned long now = millis();

    bool sw1_raw = digitalRead(SWITCH1_PIN) == LOW;
    if (sw1_raw != sw1_last_raw) {
        sw1_last_raw = sw1_raw;
        sw1_last_change_ms = now;
    }
    if ((now - sw1_last_change_ms) >= debounce_ms && sw1_pressed != sw1_last_raw) {
        sw1_pressed = sw1_last_raw;
        changed = true;
    }

    bool sw2_raw = digitalRead(SWITCH2_PIN) == LOW;
    if (sw2_raw != sw2_last_raw) {
        sw2_last_raw = sw2_raw;
        sw2_last_change_ms = now;
    }
    if ((now - sw2_last_change_ms) >= debounce_ms && sw2_pressed != sw2_last_raw) {
        sw2_pressed = sw2_last_raw;
        changed = true;
    }

    return changed;
}

// ==================== SEND STATUS ====================
void sendStatus() {
    // Format: STATUS:LED1=0/1,LED2=0/1,SW1=0/1,SW2=0/1
    Serial.print("STATUS:");
    Serial.print("LED1=");
    Serial.print(led1_state ? 1 : 0);
    Serial.print(",LED2=");
    Serial.print(led2_state ? 1 : 0);
    Serial.print(",SW1=");
    Serial.print(sw1_pressed ? 1 : 0);  // Active LOW (pressed)
    Serial.print(",SW2=");
    Serial.print(sw2_pressed ? 1 : 0);
    Serial.println();
}
