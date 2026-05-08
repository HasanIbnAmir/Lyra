#include <ESP8266WiFi.h>
#include <WiFiUDP.h>

// ─── WiFi Credentials ─────────────────────────────────────────────────────────
const char* ssid     = "lyra";
const char* password = "12345678";

// ─── UDP Config ───────────────────────────────────────────────────────────────
WiFiUDP udp;
unsigned int udpPort = 12345;
char packetBuffer[255];

// ─── Motor Pin Definitions ────────────────────────────────────────────────────
//  Left Motor  → L298N IN1, IN2, ENA
#define IN1  5   // D1
#define IN2  4   // D2
#define ENA  13  // D7

//  Right Motor → L298N IN3, IN4, ENB
#define IN3  14  // D5
#define IN4  12  // D6
#define ENB  15  // D8

// ─── Motor Control Functions ──────────────────────────────────────────────────

void stopMotors() {
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, LOW);
}

void moveForward(int speed) {
  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, HIGH);
  digitalWrite(IN4, LOW);
  analogWrite(ENA, speed);
  analogWrite(ENB, speed);
}

void moveBackward(int speed) {
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, HIGH);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, HIGH);
  analogWrite(ENA, speed);
  analogWrite(ENB, speed);
}

void turnLeft(int speed) {
  // Right motor forward, Left motor backward
  digitalWrite(IN1, LOW);
  digitalWrite(IN2, HIGH);
  digitalWrite(IN3, HIGH);
  digitalWrite(IN4, LOW);
  analogWrite(ENA, speed);
  analogWrite(ENB, speed);
}

void turnRight(int speed) {
  // Left motor forward, Right motor backward
  digitalWrite(IN1, HIGH);
  digitalWrite(IN2, LOW);
  digitalWrite(IN3, LOW);
  digitalWrite(IN4, HIGH);
  analogWrite(ENA, speed);
  analogWrite(ENB, speed);
}

// ─── Parse and Execute Command ────────────────────────────────────────────────
// Command format:  "f,speed"  |  "b,speed"  |  "l,speed"  |  "r,speed"  |  "s,0"

void handleCommand(String cmd) {
  cmd.trim();
  Serial.print("Received: ");
  Serial.println(cmd);

  int commaIndex = cmd.indexOf(',');
  if (commaIndex == -1) {
    stopMotors();
    return;
  }

  String dir   = cmd.substring(0, commaIndex);
  int    speed = cmd.substring(commaIndex + 1).toInt();
  speed = constrain(speed, 0, 255);  // Safety clamp

  // if      (dir == "f") moveForward(speed);
  // else if (dir == "b") moveBackward(speed);
  // else if (dir == "l") turnLeft(speed);
  // else if (dir == "r") turnRight(speed);
  // else                 stopMotors();   // "s" or unknown → stop


if      (dir == "f") moveBackward(speed);
else if (dir == "b") moveForward(speed);
else if (dir == "l") turnLeft(speed);
else if (dir == "r") turnRight(speed);
else                 stopMotors();   // "s" or unknown → stop


}

// ─── Setup ────────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);

  // Motor pins as output
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
  pinMode(ENA, OUTPUT);
  pinMode(ENB, OUTPUT);

  stopMotors();  // Start safe

  // Connect to WiFi
  Serial.print("\nConnecting to WiFi: ");
  Serial.println(ssid);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\n✅ WiFi Connected!");
  Serial.print("📡 IP Address: ");
  Serial.println(WiFi.localIP());

  // Start UDP
  udp.begin(udpPort);
  Serial.print("🟢 Listening on UDP port: ");
  Serial.println(udpPort);
}

// ─── Loop ─────────────────────────────────────────────────────────────────────
void loop() {
  int packetSize = udp.parsePacket();

  if (packetSize) {
    int len = udp.read(packetBuffer, sizeof(packetBuffer) - 1);
    if (len > 0) packetBuffer[len] = '\0';  // Null-terminate

    String command = String(packetBuffer);
    handleCommand(command);
  }
}
