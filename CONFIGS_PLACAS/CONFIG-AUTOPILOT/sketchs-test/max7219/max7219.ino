// --- BLOQUE 1: MAX7219_1 (6 Módulos) ---
const int dataPin1  = 24; // DinPin
const int latchPin1 = 19; // ClsPin (CS)
const int clockPin1 = 18; // ClkPin
const int numModules1 = 6;

// Envía el mismo comando a todos los módulos conectados en cascada (Perfecto para Init y loops globales)
void sendToAll(int dataPin, int clockPin, int latchPin, int numModules, byte reg, byte value) {
  digitalWrite(latchPin, LOW);
  for (int i = 0; i < numModules; i++) {
    shiftOut(dataPin, clockPin, MSBFIRST, reg);
    shiftOut(dataPin, clockPin, MSBFIRST, value);
  }
  digitalWrite(latchPin, HIGH);
}

void initMax7219(int dataPin, int clockPin, int latchPin, int numModules) {
  pinMode(dataPin, OUTPUT);
  pinMode(clockPin, OUTPUT);
  pinMode(latchPin, OUTPUT);
  
  digitalWrite(latchPin, HIGH); // Asegurar estado alto inicial
  
  sendToAll(dataPin, clockPin, latchPin, numModules, 0x0C, 0x01); // Salir de modo Shutdown
  sendToAll(dataPin, clockPin, latchPin, numModules, 0x09, 0x00); // Modo de decodificación: No decode
  sendToAll(dataPin, clockPin, latchPin, numModules, 0x0A, 0x07); // Brillo medio
  sendToAll(dataPin, clockPin, latchPin, numModules, 0x0B, 0x07); // Scan Limit: 8 dígitos
}

void setup() {
  initMax7219(dataPin1, clockPin1, latchPin1, numModules1);
}

void loop() {
  // --- 1. MOSTRAR "8." EN TODOS LOS DÍGITOS DE TODOS LOS MÓDULOS ---
  for (byte digito = 1; digito <= 8; digito++) {
    sendToAll(dataPin1, clockPin1, latchPin1, numModules1, digito, 0xFF);
    delay(5); // Pequeño delay de estabilización entre registros
  }
  delay(1000); // Esperar 1 segundo totalmente encendido

  // --- 2. APAGAR TODOS LOS DÍGITOS DE TODOS LOS MÓDULOS ---
  for (byte digito = 1; digito <= 8; digito++) {
    sendToAll(dataPin1, clockPin1, latchPin1, numModules1, digito, 0x00);
    delay(5); // Pequeño delay de estabilización entre registros
  }
  delay(1000); // Esperar 1 segundo totalmente apagado
}