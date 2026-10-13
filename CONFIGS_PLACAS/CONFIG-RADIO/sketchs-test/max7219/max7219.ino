// --- BLOQUE 1: MAX7219_1 (6 modulos en PCB fija) ---
const int dataPin1 = 37;   // DIN
const int latchPin1 = 35;  // CS/LOAD
const int clockPin1 = 33;  // CLK
const int numModules1 = 6;

// Mapa de orden real: logicalIndex -> posicion en cadena.
// Ajusta estos valores para calibrar el orden sin tocar cableado.
// Ejemplo invertido: {5,4,3,2,1,0}
int moduleMap[6] = {0, 1, 2, 3, 4, 5};

// Reloj mas lento para maximizar margen electrico en cadena larga.
const unsigned int bitPulseUs = 10;

byte frameValues[6];
unsigned long lastResyncMs = 0;

int chainIndexFromLogical(int logicalIndex) {
  if (logicalIndex < 0) {
    return 0;
  }
  if (logicalIndex >= numModules1) {
    return numModules1 - 1;
  }
  int idx = moduleMap[logicalIndex];
  if (idx < 0) {
    return 0;
  }
  if (idx >= numModules1) {
    return numModules1 - 1;
  }
  return idx;
}

void shiftOutSlow(byte value) {
  for (int bit = 7; bit >= 0; bit--) {
    digitalWrite(clockPin1, LOW);
    digitalWrite(dataPin1, (value >> bit) & 0x01);
    delayMicroseconds(bitPulseUs);
    digitalWrite(clockPin1, HIGH);
    delayMicroseconds(bitPulseUs);
  }
}

void sendPair(byte reg, byte value) {
  shiftOutSlow(reg);
  shiftOutSlow(value);
}

void sendToAll(byte reg, byte value) {
  digitalWrite(latchPin1, LOW);
  for (int i = 0; i < numModules1; i++) {
    sendPair(reg, value);
  }
  digitalWrite(latchPin1, HIGH);
  delayMicroseconds(50);
}

void sendRegisterFrame(byte reg, const byte* moduleValues) {
  digitalWrite(latchPin1, LOW);
  for (int logical = numModules1 - 1; logical >= 0; logical--) {
    int chainIndex = chainIndexFromLogical(logical);
    sendPair(reg, moduleValues[chainIndex]);
  }
  digitalWrite(latchPin1, HIGH);
  delayMicroseconds(50);
}

// Escribe un digito en toda la cadena en una sola trama (clave para no desincronizar).
void sendDigitFrame(byte digit, const byte* moduleValues) {
  sendRegisterFrame(digit, moduleValues);
}

void clearAll() {
  for (byte digit = 1; digit <= 8; digit++) {
    sendToAll(digit, 0x0F); // blank en decode mode
  }
}

void initAll() {
  // Orden robusto recomendado por datasheet.
  sendToAll(0x0F, 0x00); // Display test OFF
  sendToAll(0x0C, 0x00); // Shutdown mientras se configura
  sendToAll(0x09, 0xFF); // Decode mode BCD en 8 digitos
  sendToAll(0x0B, 0x07); // Scan limit 8 digitos
  sendToAll(0x0A, 0x0F); // Intensidad maxima para diagnostico
  clearAll();
  sendToAll(0x0C, 0x01); // Normal operation
}

void setup() {
  Serial.begin(115200);

  pinMode(dataPin1, OUTPUT);
  pinMode(clockPin1, OUTPUT);
  pinMode(latchPin1, OUTPUT);

  digitalWrite(latchPin1, HIGH);
  digitalWrite(clockPin1, LOW);
  digitalWrite(dataPin1, LOW);

  delay(100);
  initAll();
  lastResyncMs = millis();

  Serial.println("MAX7219 test robusto iniciado (6 modulos)");
  Serial.print("moduleMap: ");
  for (int i = 0; i < numModules1; i++) {
    Serial.print(moduleMap[i]);
    if (i < numModules1 - 1) {
      Serial.print(",");
    }
  }
  Serial.println();
}

void loop() {
  // Diagnostico fijo de pantalla 3 (indice logico 2).
  const int target = 2;

  // 1) DISPLAY-TEST solo en pantalla 3.
  for (int m = 0; m < numModules1; m++) {
    frameValues[m] = 0x00; // test OFF
  }
  frameValues[target] = 0x01; // test ON en pantalla 3
  sendRegisterFrame(0x0F, frameValues);
  sendRegisterFrame(0x0F, frameValues);
  Serial.println("Test A: display-test SOLO pantalla 3");
  delay(2000);

  // 2) Modo normal: escribir '8' en pantalla 3, blank en el resto.
  sendToAll(0x0F, 0x00); // salir de display-test
  for (int m = 0; m < numModules1; m++) {
    frameValues[m] = 0x0F; // blank BCD
  }
  frameValues[target] = 8;
  for (byte digit = 1; digit <= 8; digit++) {
    sendDigitFrame(digit, frameValues);
    sendDigitFrame(digit, frameValues);
  }
  Serial.println("Test B: numero 8 SOLO pantalla 3");
  delay(2000);

  // 3) Control cruzado: encender pantalla 2 y 4 para comprobar continuidad.
  for (int m = 0; m < numModules1; m++) {
    frameValues[m] = 0x0F;
  }
  frameValues[1] = 2;
  frameValues[3] = 4;
  for (byte digit = 1; digit <= 8; digit++) {
    sendDigitFrame(digit, frameValues);
  }
  Serial.println("Test C: pantalla 2=2, pantalla 4=4");
  delay(2000);
}