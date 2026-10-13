// Pines del 74HC595
const int clockPin = A13; // SH_CP
const int latchPin = A14; // ST_CP
const int dataPin  = A15; // DS
const int oePin    = 46;  // OE (activo en LOW) -> PWM global

void setup() {
  pinMode(clockPin, OUTPUT);
  pinMode(latchPin, OUTPUT);
  pinMode(dataPin, OUTPUT);
  pinMode(oePin, OUTPUT);

  // Inicialmente habilitamos el chip (OE LOW)
  digitalWrite(oePin, LOW);

  // Encendemos todos los LEDs (11111111)
  digitalWrite(latchPin, LOW);
  shiftOut(dataPin, clockPin, MSBFIRST, 0xFF);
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
