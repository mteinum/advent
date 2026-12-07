// ADV-2B klokkekilde · Seeed XIAO ESP32-C3 · Arduino (esp32 3.x), ingen ekstra biblioteker
// Modulen trykker på knappene for deg. Registeret er fortsatt 74HC74.
// Første gang: koble mobilen til wifi-nettet «ADV-2B» og velg hjemmenettet på http://192.168.4.1
#include <DNSServer.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <time.h>

const uint8_t CLK_UT = 3, RST_UT = 4;       // D1, D2: gate på T3 og T4, som står over knappene
const uint8_t Q0_INN = 5, Q1_INN = 6;       // D3, D4: Q0 og Q1 gjennom spenningsdelere
const uint8_t NISSE_LED = 7, PIR = 10;      // D5, D10: NISSE_DETECT
const char *OSLO = "CET-1CEST,M3.5.0,M10.5.0/3";

Preferences minne;
WebServer web(80);
DNSServer dns;
bool portal = false;

// Dager siden 1970-01-01 (days_from_civil, Howard Hinnant)
long dager(int y, int m, int d) {
  y -= m <= 2;
  long era = (y >= 0 ? y : y - 399) / 400;
  unsigned yoe = (unsigned)(y - era * 400);
  unsigned doy = (153 * (m > 2 ? m - 3 : m + 9) + 2) / 5 + d - 1;
  unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + doe - 719468;
}

// -1 = XX (før 1. søndag), 0..3 = 1.–4. søndag. Holder 11 til og med 6. januar.
int advent_q(int y, int m, int d) {
  int ay = (m == 1 && d <= 6) ? y - 1 : y;
  long t = dager(y, m, d), jul = dager(ay, 12, 25);
  int w = (int)((jul + 4) % 7);               // 0 = søndag (1970-01-01 var torsdag)
  long s1 = jul - (w ? w : 7) - 21;           // 1. søndag i advent
  if (t < s1) return -1;
  if (t >= jul) return 3;
  return (int)((t - s1) / 7);
}

int registeret() { return digitalRead(Q1_INN) << 1 | digitalRead(Q0_INN); }

void trykk(uint8_t pin) {
  digitalWrite(pin, HIGH); delay(200);        // transistoren kortslutter knappen
  digitalWrite(pin, LOW); delay(300);         // la RC-leddet lade seg opp igjen
}

// ---- wifi-oppsett fra mobilen
void side() {
  String s = F("<!doctype html><meta name=viewport content='width=device-width'><title>ADV-2B</title>"
               "<body style='font:16px monospace;max-width:22em;margin:2em auto'><h1>ADV-2B</h1>"
               "<p>Registeret trenger wifi for å vite hvilken dag det er.</p><form method=post action=/lagre>"
               "<p>Nett<br><input name=ssid list=nett required><datalist id=nett>");
  int n = WiFi.scanComplete();
  for (int i = 0; i < n; i++) s += "<option>" + WiFi.SSID(i) + "</option>";
  s += F("</datalist><p>Passord<br><input name=pass type=password><p><button>Lagre</button></form>");
  web.send(200, "text/html; charset=utf-8", s);
}

void lagre() {
  minne.putString("ssid", web.arg("ssid"));
  minne.putString("pass", web.arg("pass"));
  web.send(200, "text/html; charset=utf-8", F("<meta name=viewport content='width=device-width'>"
           "<body style='font:16px monospace;margin:2em'>Lagret. Registeret starter på nytt."));
  delay(1000);
  ESP.restart();
}

void start_portal() {
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP("ADV-2B");
  WiFi.scanNetworks(true);
  dns.start(53, "*", WiFi.softAPIP());        // alle adresser peker hit, så mobilen åpner siden selv
  web.on("/lagre", HTTP_POST, lagre);
  web.onNotFound(side);
  web.begin();
  portal = true;
  Serial.println("Oppsett: koble til wifi-nettet ADV-2B");
}

void setup() {
  Serial.begin(115200);
  pinMode(CLK_UT, OUTPUT); pinMode(RST_UT, OUTPUT); pinMode(NISSE_LED, OUTPUT);
  pinMode(Q0_INN, INPUT); pinMode(Q1_INN, INPUT); pinMode(PIR, INPUT_PULLDOWN);
  minne.begin("adv2b");
  String ssid = minne.getString("ssid", "");
  configTzTime(OSLO, "pool.ntp.org", "time.cloudflare.com");
  if (ssid.length()) {
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid.c_str(), minne.getString("pass", "").c_str());
  } else {
    start_portal();
  }
}

void loop() {
  static unsigned long sist = 0;
  if (portal) { dns.processNextRequest(); web.handleClient(); }
  // Feil passord eller ny ruter: åpne oppsettet igjen etter ett minutt uten nett
  if (!portal && WiFi.status() != WL_CONNECTED && millis() > 60000 && time(nullptr) < 1700000000) start_portal();

  struct tm t;
  bool vet_dato = getLocalTime(&t, 0) && t.tm_year > 120;
  bool julaften = vet_dato && t.tm_mon == 11 && t.tm_mday == 24;
  digitalWrite(NISSE_LED, julaften && digitalRead(PIR));

  if (!vet_dato || millis() - sist < 10000) return;
  sist = millis();
  int q = advent_q(t.tm_year + 1900, t.tm_mon + 1, t.tm_mday);
  if (q < 0) {
    if (registeret() != 0) trykk(RST_UT);     // XX: begge lys av
  } else {
    for (int i = 0; i < 4 && registeret() != q; i++) trykk(CLK_UT);
  }
  Serial.printf("%04d-%02d-%02d %02d:%02d  skal være %d, registeret er %d\n",
                t.tm_year + 1900, t.tm_mon + 1, t.tm_mday, t.tm_hour, t.tm_min, q, registeret());
}
