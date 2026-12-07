// ADV-2B klokkemodul · Seeed XIAO ESP32-C3 · Arduino (esp32 3.x), ingen ekstra biblioteker
// Modulen trykker på knappene for deg. Registeret er fortsatt 74HC74.
// Første gang: koble mobilen til wifi-nettet «ADV-2B» og velg hjemmenettet på http://192.168.4.1
// Etterpå: http://adv2b.local viser dato, register og nisselogg.
#include <DNSServer.h>
#include <ESPmDNS.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <time.h>

const uint8_t CLK_UT = 3, RST_UT = 4;       // D1, D2: gate på T3 og T4, som står over knappene
const uint8_t Q0_INN = 5, Q1_INN = 6;       // D3, D4: Q0 og Q1 gjennom spenningsdelere
const uint8_t NISSE_LED = 7, PIR = 10;      // D5, D10: NISSE_DETECT
const uint8_t SUMMER = 20;                  // D7: piezo gjennom R14
const char *OSLO = "CET-1CEST,M3.5.0,M10.5.0/3";

// Still på disse etter smak
const int NATT_FRA = 23, NATT_TIL = 7;      // lysene er av fra kl. 23 til kl. 7. Like tall slår av nattmodus.
const bool LYD = true;                      // piezo ved ny søndag og når nissen oppdages
const int LOGG_MAKS = 24;

Preferences minne;
WebServer web(80);
DNSServer dns;
bool portal = false;
uint16_t logg[LOGG_MAKS];                   // minutter etter midnatt 24. desember
int logg_n = 0;

// Dager siden 1970-01-01 (days_from_civil, Howard Hinnant)
long dager(int y, int m, int d) {
  y -= m <= 2;
  long era = (y >= 0 ? y : y - 399) / 400;
  unsigned yoe = (unsigned)(y - era * 400);
  unsigned doy = (153 * (m > 2 ? m - 3 : m + 9) + 2) / 5 + d - 1;
  unsigned doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
  return era * 146097 + doe - 719468;
}

// 1. søndag i advent for året julen hører til, som dager siden 1970
long forste_sondag(int ay) {
  long jul = dager(ay, 12, 25);
  int w = (int)((jul + 4) % 7);               // 0 = søndag (1970-01-01 var torsdag)
  return jul - (w ? w : 7) - 21;
}

// -1 = XX (før 1. søndag), 0..3 = 1.–4. søndag. Holder 11 til og med 6. januar.
int advent_q(int y, int m, int d) {
  int ay = (m == 1 && d <= 6) ? y - 1 : y;
  long t = dager(y, m, d), jul = dager(ay, 12, 25), s1 = forste_sondag(ay);
  if (t < s1) return -1;
  if (t >= jul) return 3;
  return (int)((t - s1) / 7);
}

int registeret() { return digitalRead(Q1_INN) << 1 | digitalRead(Q0_INN); }

void trykk(uint8_t pin) {
  digitalWrite(pin, HIGH); delay(200);        // transistoren kortslutter knappen
  digitalWrite(pin, LOW); delay(300);         // la RC-leddet lade seg opp igjen
}

void sett(int q) {                            // 0 med reset, resten ved å telle
  if (q == 0) { if (registeret() != 0) trykk(RST_UT); return; }
  for (int i = 0; i < 4 && registeret() != q; i++) trykk(CLK_UT);
}

void pip(int hz, int ms) {
  if (!LYD) { delay(ms); return; }
  tone(SUMMER, hz); delay(ms); noTone(SUMMER);
}

// Ny søndag: registeret teller en hel runde, og piezoen spiller én tone per tent bit før den lander
void seremoni(int q) {
  for (int i = 0; i < 4; i++) { trykk(CLK_UT); pip(523 + 131 * registeret(), 120); }
  sett(q);
  const int toner[] = {523, 659, 784, 1047};
  for (int i = 0; i <= q; i++) { pip(toner[i], 180); delay(60); }
}

// ---- nisseloggen: hver bevegelse 24. desember, høyst én i minuttet
void logg_les(int aar) {                      // aar = året julen hører til
  if (minne.getInt("aar", 0) != aar) { minne.putInt("aar", aar); minne.remove("logg"); }
  logg_n = minne.isKey("logg") ? minne.getBytes("logg", logg, sizeof logg) / sizeof logg[0] : 0;
}

void logg_skriv(int minutt) {
  if (logg_n && logg[logg_n - 1] == minutt) return;
  if (logg_n == LOGG_MAKS) return;
  logg[logg_n++] = minutt;
  minne.putBytes("logg", logg, logg_n * sizeof logg[0]);
  pip(1568, 60); delay(40); pip(2093, 90);
}

// ---- nettsider: oppsett når modulen mangler nett, ellers status
const char HODE[] PROGMEM = "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
                            "<title>ADV-2B</title><body style='font:16px monospace;max-width:24em;margin:2em auto;padding:0 1em'><h1>ADV-2B</h1>";

void oppsett() {
  String s = FPSTR(HODE);
  s += F("<p>Registeret trenger wifi for å vite hvilken dag det er.</p><form method=post action=/lagre>"
         "<p>Nett<br><input name=ssid list=nett required><datalist id=nett>");
  int n = WiFi.scanComplete();
  for (int i = 0; i < n; i++) s += "<option>" + WiFi.SSID(i) + "</option>";
  s += F("</datalist><p>Passord<br><input name=pass type=password><p><button>Lagre</button></form>");
  web.send(200, "text/html", s);
}

void lagre() {
  minne.putString("ssid", web.arg("ssid"));
  minne.putString("pass", web.arg("pass"));
  web.send(200, "text/html", String(FPSTR(HODE)) + F("<p>Lagret. Registeret starter på nytt."));
  delay(1000);
  ESP.restart();
}

void status() {
  struct tm t;
  if (portal || !getLocalTime(&t, 0) || t.tm_year < 120) { oppsett(); return; }
  int y = t.tm_year + 1900, m = t.tm_mon + 1, d = t.tm_mday, q = advent_q(y, m, d), r = registeret();
  char linje[96];
  String s = FPSTR(HODE);
  snprintf(linje, sizeof linje, "<p>%02d.%02d.%04d kl. %02d:%02d", d, m, y, t.tm_hour, t.tm_min);
  s += linje;
  snprintf(linje, sizeof linje, "<p>Registeret: %d%d<br>Kalenderen: %s", r >> 1, r & 1,
           q < 0 ? "XX" : q == 0 ? "00" : q == 1 ? "01" : q == 2 ? "10" : "11");
  s += linje;
  if (q < 3) {
    long igjen = forste_sondag(y) + 7L * (q + 1) - dager(y, m, d);
    snprintf(linje, sizeof linje, "<br>Neste søndag i advent: om %ld dager", igjen);
    s += linje;
  }
  s += F("<h2 style='font-size:16px'>NISSE_DETECT</h2>");
  bool jul = (m == 12 && d >= 24) || (m == 1 && d <= 6);
  if (jul) logg_les(m == 1 ? y - 1 : y);
  if (!jul) s += F("<p>Sover til 24. desember.");
  else if (!logg_n) s += F("<p>Ingen nisse sett. Ennå.");
  else {
    s += F("<p>Bevegelse 24. desember:<br>");
    for (int i = 0; i < logg_n; i++) { snprintf(linje, sizeof linje, "kl. %02d:%02d<br>", logg[i] / 60, logg[i] % 60); s += linje; }
  }
  web.send(200, "text/html", s);
}

void start_portal() {
  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP("ADV-2B");
  WiFi.scanNetworks(true);
  dns.start(53, "*", WiFi.softAPIP());        // alle adresser peker hit, så mobilen åpner siden selv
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
    WiFi.setHostname("adv2b");
    WiFi.begin(ssid.c_str(), minne.getString("pass", "").c_str());
    MDNS.begin("adv2b");
  } else {
    start_portal();
  }
  web.on("/lagre", HTTP_POST, lagre);
  web.onNotFound(status);
  web.begin();
}

void loop() {
  static unsigned long sist = 0;
  static bool pir_sist = false;
  if (portal) dns.processNextRequest();
  web.handleClient();
  // Feil passord eller ny ruter: åpne oppsettet igjen etter ett minutt uten nett
  if (!portal && WiFi.status() != WL_CONNECTED && millis() > 60000 && time(nullptr) < 1700000000) start_portal();

  struct tm t;
  if (!getLocalTime(&t, 0) || t.tm_year < 120) return;
  int y = t.tm_year + 1900, m = t.tm_mon + 1, d = t.tm_mday;

  bool julaften = m == 12 && d == 24, pir = digitalRead(PIR);
  digitalWrite(NISSE_LED, julaften && pir);
  if (julaften && pir && !pir_sist) { logg_les(y); logg_skriv(t.tm_hour * 60 + t.tm_min); }
  pir_sist = pir;

  if (millis() - sist < 10000) return;
  sist = millis();
  int q = advent_q(y, m, d), merke = (m == 1 ? y - 1 : y) * 4 + q;   // ett merke per søndag per år
  bool natt = NATT_FRA != NATT_TIL &&
              (NATT_FRA > NATT_TIL ? t.tm_hour >= NATT_FRA || t.tm_hour < NATT_TIL : t.tm_hour >= NATT_FRA && t.tm_hour < NATT_TIL);
  if (q < 0 || natt) {
    sett(0);                                  // XX og natt: begge lys av
  } else if (q > 0 && minne.getInt("vist", -1) != merke) {
    seremoni(q);                              // første gang denne søndagens tilstand vises
    minne.putInt("vist", merke);
  } else {
    sett(q);
  }
  Serial.printf("%04d-%02d-%02d %02d:%02d  kalender %d, register %d%s\n", y, m, d, t.tm_hour, t.tm_min, q, registeret(), natt ? ", natt" : "");
}
