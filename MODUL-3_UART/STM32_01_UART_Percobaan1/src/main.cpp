#include <Arduino.h>

// Adjust these pins to match your hardware wiring.
static const uint8_t LED1_PIN = PB12;
static const uint8_t LED2_PIN = PB13;
static const uint8_t SW1_PIN = PB0;
static const uint8_t SW2_PIN = PB1;

static bool led1State = false;
static bool led2State = false;
static bool sw1State = false;
static bool sw2State = false;

static String rxBuffer;
HardwareSerial &uart = Serial1;

void applyLedStates() {
    digitalWrite(LED1_PIN, led1State ? HIGH : LOW);
    digitalWrite(LED2_PIN, led2State ? HIGH : LOW);
}

void readSwitchStates() {
    // INPUT_PULLUP: pressed button reads LOW, so invert the logic.
    sw1State = (digitalRead(SW1_PIN) == LOW);
    sw2State = (digitalRead(SW2_PIN) == LOW);
}

void sendStatus() {
    uart.print("STAT,");
    uart.print(led1State ? 1 : 0);
    uart.print(',');
    uart.print(led2State ? 1 : 0);
    uart.print(',');
    uart.print(sw1State ? 1 : 0);
    uart.print(',');
    uart.println(sw2State ? 1 : 0);
}

void handleCommand(String cmd) {
    cmd.trim();
    cmd.toUpperCase();

    if (cmd == "LED1 ON") {
        led1State = true;
        applyLedStates();
        uart.println("ACK,LED1,ON");
        return;
    }

    if (cmd == "LED1 OFF") {
        led1State = false;
        applyLedStates();
        uart.println("ACK,LED1,OFF");
        return;
    }

    if (cmd == "LED2 ON") {
        led2State = true;
        applyLedStates();
        uart.println("ACK,LED2,ON");
        return;
    }

    if (cmd == "LED2 OFF") {
        led2State = false;
        applyLedStates();
        uart.println("ACK,LED2,OFF");
        return;
    }

    if (cmd == "GET") {
        readSwitchStates();
        sendStatus();
        return;
    }

    if (cmd == "PING") {
        uart.println("PONG");
        return;
    }

    uart.print("ERR,UNKNOWN_CMD,");
    uart.println(cmd);
}

void setup() {
    pinMode(LED1_PIN, OUTPUT);
    pinMode(LED2_PIN, OUTPUT);
    pinMode(SW1_PIN, INPUT_PULLUP);
    pinMode(SW2_PIN, INPUT_PULLUP);

    applyLedStates();
    readSwitchStates();

    uart.begin(115200);
    delay(2000);
    uart.println("UART Control Ready");
    uart.println("Commands: LED1 ON/OFF, LED2 ON/OFF, GET, PING");
    sendStatus();
}

void loop() {
    while (uart.available()) {
        char c = (char)uart.read();

        if (c == '\n' || c == '\r') {
            if (rxBuffer.length() > 0) {
                handleCommand(rxBuffer);
                rxBuffer = "";
            }
        } else {
            rxBuffer += c;
            if (rxBuffer.length() > 64) {
                rxBuffer = "";
                uart.println("ERR,LINE_TOO_LONG");
            }
        }
    }

    static uint32_t lastSendMs = 0;
    static bool lastSw1 = false;
    static bool lastSw2 = false;

    readSwitchStates();

    bool changed = (sw1State != lastSw1) || (sw2State != lastSw2);
    bool periodic = (millis() - lastSendMs) >= 300;

    if (changed || periodic) {
        sendStatus();
        lastSw1 = sw1State;
        lastSw2 = sw2State;
        lastSendMs = millis();
    }
}
