/*
 * glass-deck -- Milestone 1 bench HUD mock
 * -----------------------------------------
 * Draws a static "netrunner" menu on a 0.96" SSD1306 (128x64, I2C) so you have
 * something legible to focus through on the bench optics rig. Display only --
 * no radios. The selection auto-cycles and the caret blinks so you can confirm
 * the panel is alive while you tune focus.
 *
 * Board: Arduino Uno R3 (on hand, COM5)
 *
 * Wiring (Uno hardware I2C):
 *   OLED VCC -> 5V   (use 3V3 if your module's silkscreen says 3.3V only)
 *   OLED GND -> GND
 *   OLED SDA -> A4
 *   OLED SCL -> A5
 *   I2C address: 0x3C  (some modules are 0x3D -- see OLED_ADDR below)
 *
 * Libraries (Arduino Library Manager):
 *   "Adafruit SSD1306"  and  "Adafruit GFX Library"
 *
 * See ../README.md for flashing commands and ../../docs/OPTICS.md for the optics.
 */

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET   -1       // share the Arduino reset line
#define OLED_ADDR    0x3C     // if the screen stays blank, try 0x3D and re-upload

// --- combiner mirror fix ---
// The beamsplitter reflects the display once, so the HUD reads mirrored through
// it (the magnifier lens does NOT flip it back). Pre-mirror to match the fold:
//   combiner folds the path sideways (typical bench)  -> MIRROR_X 1, MIRROR_Y 0
//   combiner folds it up/down (brow mount, M2 on)     -> MIRROR_X 0, MIRROR_Y 1
//   no combiner (looking at the OLED directly)        -> both 0
// Both at 1 = rotated 180 deg, not a mirror. Done in the SSD1306 itself, so
// the drawing code below never changes. Wrong through the combiner? Swap them.
#define MIRROR_X 1
#define MIRROR_Y 0

Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

// --- mock menu content (stand-in for what the gauntlet will send over BLE) ---
const char* TITLE = "ROBOT 02";
const char* STATE = "ARMED";
const char* ITEMS[] = { "SPIN", "PATROL", "RETURN", "HALT" };
const int   NUM_ITEMS = 4;

int selected = 0;
bool blinkOn = true;
unsigned long lastStep = 0;
unsigned long lastBlink = 0;
const unsigned long STEP_MS  = 1200;  // auto-advance selection (looks alive)
const unsigned long BLINK_MS = 400;   // caret blink rate

void drawHUD() {
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);

  // Title (left) + state (right-aligned)
  display.setCursor(0, 0);
  display.print(TITLE);

  int16_t x1, y1; uint16_t w, h;
  display.getTextBounds(STATE, 0, 0, &x1, &y1, &w, &h);
  display.setCursor(SCREEN_WIDTH - w, 0);
  display.print(STATE);

  display.drawFastHLine(0, 10, SCREEN_WIDTH, SSD1306_WHITE);

  // Menu items, 12 px per row starting at y=16 (rows at 16/28/40/52)
  int y = 16;
  for (int i = 0; i < NUM_ITEMS; i++) {
    display.setCursor(0, y);
    if (i == selected) display.print(blinkOn ? "> " : "  ");
    else               display.print("  ");
    display.print(ITEMS[i]);
    y += 12;
  }

  display.display();
}

void setup() {
  Wire.begin();
  if (!display.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
    for (;;) {}  // halt: blank screen => wrong address (try 0x3D) or wiring
  }
  // Adafruit's begin() sets column remap 0xA1 and row scan 0xC8 (normal view).
  // Sending the other value of each flips that axis in hardware.
  display.ssd1306_command(MIRROR_X ? SSD1306_SEGREMAP : (SSD1306_SEGREMAP | 0x1));
  display.ssd1306_command(MIRROR_Y ? SSD1306_COMSCANINC : SSD1306_COMSCANDEC);
  display.clearDisplay();
  display.display();
  lastStep = millis();
  lastBlink = millis();
}

void loop() {
  unsigned long now = millis();

  if (now - lastBlink >= BLINK_MS) { blinkOn = !blinkOn; lastBlink = now; }
  if (now - lastStep  >= STEP_MS)  { selected = (selected + 1) % NUM_ITEMS; lastStep = now; }

  drawHUD();
  delay(30);
}
