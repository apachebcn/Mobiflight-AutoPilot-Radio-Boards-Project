const int clockPin = 32; // Pin 11 del 74HC595 (SH_CP) -> Digital 67
const int latchPin = 36; // Pin 12 del 74HC595 (ST_CP) -> Digital 68
const int dataPin  = 34; // Pin 14 del 74HC595 (DS)    -> Digital 69
const int oePin    = 7;  // Pin 13 del 74HC595 (OE)    -> Control de Brillo / Habilitación

void setup() {
  pinMode(clockPin, OUTPUT);
  pinMode(latchPin, OUTPUT);
  pinMode(dataPin, OUTPUT);
  pinMode(oePin, OUTPUT);

  // Inicialmente habilitamos el chip (OE LOW)
  digitalWrite(oePin, LOW);

  // Encendemos todos los LEDs (11111111)
  digitalWrite(latchPin, LOW);
  shiftOut(dataPin, clockPin, MSBFIRST, 255); // Chip 3
  shiftOut(dataPin, clockPin, MSBFIRST, 255); // Chip 2
  shiftOut(dataPin, clockPin, MSBFIRST, 255); // Chip 1
  digitalWrite(latchPin, HIGH);
}

void loop() {
  // --- FADE IN (brillo sube) ---
  for (int pwm = 255; pwm >= 0; pwm--) {
    analogWrite(oePin, pwm);  
    delay(5);
  }

  // --- FADE OUT (brillo baja) ---
  for (int pwm = 0; pwm <= 255; pwm++) {
    analogWrite(oePin, pwm);
    delay(5);
  }
}
