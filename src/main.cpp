#include <Arduino.h>
#include <ESP8266WiFi.h>
#include <ESP8266WebServer.h>
#include <ESP8266HTTPUpdateServer.h>
#include <ArduinoJson.h>
#include <TFT_eSPI.h>
#include <SPI.h>

// Instantiate TFT_eSPI driver (uses build_flags from platformio.ini)
TFT_eSPI tft = TFT_eSPI();

// Web Server & OTA Server
ESP8266WebServer server(80);
ESP8266HTTPUpdateServer httpUpdater;

// Hardware Metrics Data
struct SystemStats {
  float cpuPercent = 0.0;
  float ramPercent = 0.0;
  float ramUsedGB = 0.0;
  float ramTotalGB = 16.0;
  unsigned long lastUpdate = 0;
  bool connected = false;
};

SystemStats sysStats;

// Helper to pick color based on usage percentage
uint16_t getUsageColor(float percent) {
  if (percent < 50.0) return TFT_GREEN;
  if (percent < 80.0) return TFT_YELLOW;
  return TFT_RED;
}

void drawDashboard() {
  // Dark Background
  tft.fillScreen(0x0821);

  // Header Bar
  tft.fillRect(0, 0, 240, 28, 0x18E3);
  tft.setTextColor(TFT_CYAN, 0x18E3);
  tft.setTextSize(2);
  tft.setCursor(20, 6);
  tft.print("MAC M4 MONITOR");

  // --- CPU SECTION ---
  tft.fillRoundRect(10, 36, 220, 82, 8, 0x18C3);
  tft.drawRoundRect(10, 36, 220, 82, 8, TFT_BLUE);
  
  tft.setTextColor(TFT_WHITE, 0x18C3);
  tft.setTextSize(2);
  tft.setCursor(20, 44);
  tft.print("CPU LOAD");

  uint16_t cpuColor = getUsageColor(sysStats.cpuPercent);
  tft.setTextColor(cpuColor, 0x18C3);
  tft.setTextSize(3);
  tft.setCursor(130, 42);
  tft.printf("%3.0f%%", sysStats.cpuPercent);

  // CPU Progress Bar
  tft.drawRect(20, 78, 200, 16, TFT_WHITE);
  int cpuBarWidth = map((int)constrain(sysStats.cpuPercent, 0, 100), 0, 100, 0, 196);
  tft.fillRect(22, 80, cpuBarWidth, 12, cpuColor);

  // --- RAM SECTION ---
  tft.fillRoundRect(10, 126, 220, 82, 8, 0x18C3);
  tft.drawRoundRect(10, 126, 220, 82, 8, TFT_MAGENTA);
  
  tft.setTextColor(TFT_WHITE, 0x18C3);
  tft.setTextSize(2);
  tft.setCursor(20, 134);
  tft.print("RAM USAGE");

  uint16_t ramColor = getUsageColor(sysStats.ramPercent);
  tft.setTextColor(ramColor, 0x18C3);
  tft.setTextSize(3);
  tft.setCursor(130, 132);
  tft.printf("%3.0f%%", sysStats.ramPercent);

  // RAM Progress Bar
  tft.drawRect(20, 168, 200, 16, TFT_WHITE);
  int ramBarWidth = map((int)constrain(sysStats.ramPercent, 0, 100), 0, 100, 0, 196);
  tft.fillRect(22, 170, ramBarWidth, 12, ramColor);

  // RAM Details line
  tft.setTextColor(TFT_CYAN, 0x18C3);
  tft.setTextSize(1);
  tft.setCursor(20, 190);
  tft.printf("%.1f GB / %.1f GB", sysStats.ramUsedGB, sysStats.ramTotalGB);

  // Footer Status
  tft.fillRect(0, 218, 240, 22, TFT_BLACK);
  tft.setTextColor(sysStats.connected ? TFT_GREEN : TFT_RED, TFT_BLACK);
  tft.setTextSize(1);
  tft.setCursor(10, 224);
  if (sysStats.connected) {
    tft.printf("STATUS: LIVE (%s)", WiFi.localIP().toString().c_str());
  } else {
    tft.print("STATUS: WAITING FOR MAC DATA...");
  }
}

// API Handler to Receive MAC Stats JSON
void handleApiStats() {
  if (server.hasArg("plain") == false) {
    server.send(400, "text/plain", "Body missing");
    return;
  }

  String body = server.arg("plain");
  DynamicJsonDocument doc(512);
  DeserializationError error = deserializeJson(doc, body);

  if (error) {
    server.send(400, "text/plain", "Invalid JSON");
    return;
  }

  sysStats.cpuPercent = doc["cpu"] | 0.0;
  sysStats.ramPercent = doc["ram"] | 0.0;
  sysStats.ramUsedGB = doc["ram_used_gb"] | 0.0;
  sysStats.ramTotalGB = doc["ram_total_gb"] | 16.0;
  sysStats.lastUpdate = millis();
  sysStats.connected = true;

  drawDashboard();
  server.send(200, "application/json", "{\"status\":\"ok\"}");
}

// Main Web Page for OTA & Dashboard
void handleRoot() {
  String html = "<!DOCTYPE html><html><head><title>Mac Hardware Monitor</title>";
  html += "<meta name='viewport' content='width=device-width, initial-scale=1'>";
  html += "<style>body{font-family:sans-serif;background:#121212;color:#fff;text-align:center;padding:20px;}";
  html += ".card{background:#1e1e1e;border-radius:10px;padding:20px;margin:15px auto;max-width:400px;box-shadow:0 4px 6px rgba(0,0,0,0.3);}";
  html += ".btn{background:#34c759;color:#fff;border:none;padding:10px 20px;border-radius:5px;text-decoration:none;font-weight:bold;}";
  html += "</style></head><body>";
  html += "<h1>🖥️ Mac Hardware Monitor</h1>";
  html += "<div class='card'><h2>Live Status: " + String(sysStats.connected ? "ONLINE" : "WAITING") + "</h2>";
  html += "<p>CPU Load: " + String(sysStats.cpuPercent, 1) + "%</p>";
  html += "<p>RAM Usage: " + String(sysStats.ramPercent, 1) + "% (" + String(sysStats.ramUsedGB, 1) + " GB / " + String(sysStats.ramTotalGB, 1) + " GB)</p>";
  html += "</div>";
  html += "<div class='card'><h2>Firmware Update</h2>";
  html += "<a href='/update' class='btn'>Wireless OTA Update Page</a>";
  html += "</div></body></html>";
  
  server.send(200, "text/html", html);
}

void setup() {
  Serial.begin(115200);

  // Initialize TFT_eSPI Driver for ST7789
  tft.init();
  tft.setRotation(0);
  tft.fillScreen(TFT_BLACK);

  // Splash Screen
  tft.setTextColor(TFT_CYAN, TFT_BLACK);
  tft.setTextSize(2);
  tft.setCursor(20, 80);
  tft.println("MAC MONITOR");
  tft.setTextSize(1);
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setCursor(30, 120);
  tft.println("Connecting Wi-Fi...");

  // Auto Wi-Fi Connect (or Fail-Safe AP Mode)
  WiFi.mode(WIFI_STA);
  WiFi.begin(); // Re-uses saved Wi-Fi credentials from SD PRO memory!

  int timeout = 0;
  while (WiFi.status() != WL_CONNECTED && timeout < 15) {
    delay(500);
    timeout++;
  }

  if (WiFi.status() != WL_CONNECTED) {
    // Fail-Safe AP Mode if Wi-Fi disconnected
    WiFi.mode(WIFI_AP);
    WiFi.softAP("SDPRO-RECOVERY", "12345678");
    Serial.println("Fail-Safe AP Mode started: SDPRO-RECOVERY @ 192.168.4.1");
  }

  // Setup Web Server & OTA Server
  httpUpdater.setup(&server, "/update");
  server.on("/", handleRoot);
  server.on("/api/stats", HTTP_POST, handleApiStats);
  server.begin();

  drawDashboard();
}

void loop() {
  server.handleClient();

  // Timeout check: Mark offline if no Mac update received in 10 seconds
  if (sysStats.connected && (millis() - sysStats.lastUpdate > 10000)) {
    sysStats.connected = false;
    drawDashboard();
  }
}
