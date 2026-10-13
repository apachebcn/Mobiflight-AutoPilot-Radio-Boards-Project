// Definición de pines según tu XML
const int dioPin = 30; // DinPin
const int clkPin = 28; // ClkPin

// Funciones de control de bajo nivel para el protocolo TM1637
void tm1637Start() {
  digitalWrite(dioPin, LOW);
  delayMicroseconds(50);
}

void tm1637Stop() {
  digitalWrite(dioPin, LOW);
  delayMicroseconds(50);
  digitalWrite(clkPin, HIGH);
  delayMicroseconds(50);
  digitalWrite(dioPin, HIGH);
  delayMicroseconds(50);
}

void tm1637WriteByte(byte data) {
  for (byte i = 0; i < 8; i++) {
    digitalWrite(clkPin, LOW);
    delayMicroseconds(50);
    digitalWrite(dioPin, (data & 0x01) ? HIGH : LOW);
    data >>= 1;
    digitalWrite(clkPin, HIGH);
    delayMicroseconds(50);
  }
  
  // Pulso de ACK (Reconocimiento)
  digitalWrite(clkPin, LOW);
  pinMode(dioPin, INPUT);
  delayMicroseconds(50);
  digitalWrite(clkPin, HIGH);
  delayMicroseconds(50);
  pinMode(dioPin, OUTPUT);
}

void sendCommand(byte cmd) {
  tm1637Start();
  tm1637WriteByte(cmd);
  tm1637Stop();
}

void setup() {
  pinMode(clkPin, OUTPUT);
  pinMode(dioPin, OUTPUT);
  digitalWrite(clkPin, HIGH);
  digitalWrite(dioPin, HIGH);
}

void loop() {
  // --- 1. MOSTRAR "HELO" ---
  // Mapas de segmentos (0 = apagado, 1 = encendido) para cada letra
  byte helo[] = {
    0x76, // H
    0x79, // E
    0x38, // L
    0x3F  // O
  };

  sendCommand(0x40); // Auto-incremento de dirección
  tm1637Start();
  tm1637WriteByte(0xC0); // Empezar en el primer dígito (ID de registro 0)
  for (int i = 0; i < 4; i++) {
    tm1637WriteByte(helo[i]);
  }
  tm1637Stop();
  sendCommand(0x8F); // Encender pantalla + Máximo brillo (0x88 min, 0x8F máx)
  
  delay(1500); // Mantener 1.5 segundos

  // --- 2. MOSTRAR "8888" (TODOS LOS SEGMENTOS ENCENDIDOS) ---
  sendCommand(0x40);
  tm1637Start();
  tm1637WriteByte(0xC0);
  for (int i = 0; i < 4; i++) {
    tm1637WriteByte(0xFF); // 0xFF enciende los 7 segmentos + puntos
  }
  tm1637Stop();
  
  delay(1500); // Mantener 1.5 segundos
}