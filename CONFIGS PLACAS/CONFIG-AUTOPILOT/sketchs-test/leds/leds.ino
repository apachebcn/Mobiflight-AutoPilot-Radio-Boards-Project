const int clockPin = 32; // Pin 11 del 74HC595 (SH_CP) -> Digital 67
const int latchPin = 36; // Pin 12 del 74HC595 (ST_CP) -> Digital 68
const int dataPin  = 34; // Pin 14 del 74HC595 (DS)    -> Digital 69
const int oePin    = 7;  // Pin 13 del 74HC595 (OE)    -> Control de Brillo / Habilitación

void setup() {
  // Configurar todos los pines como salidas
  pinMode(clockPin, OUTPUT);
  pinMode(latchPin, OUTPUT);
  pinMode(dataPin, OUTPUT);
  pinMode(oePin, OUTPUT);

  // Habilitamos el chip poniendo OE en LOW (GND) de forma nativa
  digitalWrite(oePin, LOW); 
}

void loop() {
  // --- 1. ENCENDER TODOS LOS LEDS ---
  digitalWrite(latchPin, LOW);
  // Enviamos 8 bits en "alto" (11111111) para encender las 8 salidas
  shiftOut(dataPin, clockPin, MSBFIRST, 255); // Chip 3
  shiftOut(dataPin, clockPin, MSBFIRST, 255); // Chip 2
  shiftOut(dataPin, clockPin, MSBFIRST, 255); // Chip 1
  digitalWrite(latchPin, HIGH);
  
  delay(1000); // Esperar 1 segundo

  // --- 2. APAGAR TODOS LOS LEDS ---
  digitalWrite(latchPin, LOW);

  shiftOut(dataPin, clockPin, MSBFIRST, 0); // Chip 3
  shiftOut(dataPin, clockPin, MSBFIRST, 0); // Chip 2
  shiftOut(dataPin, clockPin, MSBFIRST, 0); // Chip 1

  digitalWrite(latchPin, HIGH);

  delay(1000); // Esperar 1 segundo
}