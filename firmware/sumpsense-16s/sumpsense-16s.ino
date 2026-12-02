/*
 * SumpSense-16s: Füllstandssensor mit Gieß-Automatik (ESP32-H2), Zigbee oder Thread.
 *
 * Varianten, gewählt beim Bauen (firmware/build-16s.sh):
 *   Zigbee Router    (ZIGBEE_MODE_ZCZR) Netzteil, misst jede Sekunde, OTA.
 *   Zigbee schlafend (ZIGBEE_MODE_ED)   Akku 3,3 V: Tiefschlaf, wacht alle
 *         SLEEP_S auf, misst, regelt und funkt nur bei Änderung oder
 *         stündlich. Beim Gießen wach bis das Ventil zu ist. Kein OTA.
 *   Thread Router    (SS_THREAD)        Matter über Thread, Netzteil.
 *
 * Zigbee, nur Standard-Cluster aus der ZCL:
 *   EP 1  Analog Input   "Wasserstand"     0..80 mm, Raster 5 mm
 *   EP 2  On/Off (Steckdose)  Ventil       Magnetventil an GPIO0
 *   EP 3  On/Off (Steckdose)  Automatik    Gieß-Automatik an/aus
 *   EP 4  Analog Output  "Untere Schwelle" Ventil auf bei Stand <= Wert
 *   EP 5  Analog Output  "Obere Schwelle"  Ventil zu bei Stand >= Wert
 *   EP 6  Binary Input   "Stoerung"        Laufzeit überschritten / Sensorfehler
 * Dazu OTA-Client (Cluster 0x0019) auf EP 1 (nur Router).
 *
 * Thread (Matter), Inbetriebnahme per BLE, Code auf der USB-Konsole:
 *   Feuchtesensor  Wasserstand in % (0..100 % = 0..SS_MAX_MM)
 *   Water Valve    Ventil
 *   Steckdose      Automatik
 *   Kontaktsensor  Störung (offen = Störung)
 *   Schwellen nur über die USB-Konsole (Befehl "hilfe").
 *
 * Pairing JP1 PAIR (GPIO9, weckt auch aus dem Tiefschlaf):
 *   kurz      Werte sofort senden; ohne Netz: Pairing neu starten.
 *             Endgerät: zusätzlich WINDOW_S wach für Befehle aus dem Netz
 *   3 s       Trocken-Kalibrierung (Stab muss trocken sein)
 *   6 s       Netz verlassen und neu pairen
 *   12 s      Werksreset (Netz und Einstellungen)
 *
 * Bauen: firmware/build-16s.sh internal|external zigbee|thread router|schlaf
 *   (Arduino-ESP32 3.3.x, ESP32-H2; Platine über SS_BOARD).
 * Siehe README.md im Repo-Wurzelverzeichnis.
 */
#if defined(SS_THREAD) && SS_THREAD
#if defined(ZIGBEE_MODE_ZCZR) || defined(ZIGBEE_MODE_ED)
#error "Thread: Zigbee mode auf Disabled stellen"
#endif
#define SS_ZIGBEE 0
#define SS_SLEEPY 0
#elif defined(ZIGBEE_MODE_ZCZR)
#define SS_ZIGBEE 1
#define SS_SLEEPY 0
#elif defined(ZIGBEE_MODE_ED)
#define SS_ZIGBEE 1
#define SS_SLEEPY 1
#else
#error "Zigbee mode ZCZR (Router) oder ED (Akku) wählen, oder mit -DSS_THREAD=1 bauen"
#endif

#if SS_ZIGBEE
#include <Zigbee.h>
#else
#include <Matter.h>
#include "ss_matter_valve.h"
#endif
#include <Preferences.h>
#include "ss_logic.h"
#include "ss_sense.h"

#define FW_VERSION      0x01000000          /* 1.0.0 */
#define FW_DATE         "2026-11-13"
#define MEASURE_MS      1000
#define BTN_CALIBRATE_MS 3000
#define BTN_REJOIN_MS   6000
#define BTN_RESET_MS    12000

#if SS_SLEEPY
#include <esp_sleep.h>
#define SLEEP_S         300                 /* Messabstand im Tiefschlaf */
#define HEARTBEAT_MS    (60UL * 60 * 1000)  /* spätestens so oft funken (< ed_timeout) */
#define AWAKE_MS        1500                /* nach dem Senden wach, Nachrichten vom Parent abholen */
#define WINDOW_S        120                 /* Wachfenster nach Einschalten und PAIR kurz */
#define JOIN_TIMEOUT_MS 10000
#define SS_KEEP         RTC_DATA_ATTR       /* übersteht den Tiefschlaf */
#else
#define SS_KEEP
#endif

#if SS_ZIGBEE
ZigbeeAnalog      zbLevel(1);
ZigbeePowerOutlet zbValve(2);
ZigbeePowerOutlet zbAuto(3);
ZigbeeAnalog      zbLower(4);
ZigbeeAnalog      zbUpper(5);
ZigbeeBinary      zbFault(6);
#else
MatterHumiditySensor mtLevel;
MatterWaterValve     mtValve;
MatterOnOffPlugin    mtAuto;
MatterContactSensor  mtFault;
#endif

static Preferences prefs;
static ss_cfg_t  cfg;
SS_KEEP static ss_ctrl_t ctrl;
SS_KEEP static uint32_t  ref[SS_STAGES];  /* trockene Referenz je Stufe */
static uint32_t  raw[SS_STAGES];
SS_KEEP static bool      wet[SS_STAGES];
SS_KEEP static int16_t   level_mm = -1;
SS_KEEP static bool      have_ref = false;
static volatile bool cfg_dirty = false;
static volatile bool report_now = false;

#if SS_SLEEPY
/* Uhr über den Tiefschlaf hinweg und zuletzt gemeldeter Stand */
SS_KEEP static uint32_t   rtc_base_ms;
SS_KEEP static uint32_t   last_report_ms;
SS_KEEP static int16_t    rep_level = -2;
SS_KEEP static bool       rep_valve, rep_auto;
SS_KEEP static ss_fault_t rep_fault;
static uint32_t awake_until;              /* millis(), bis dahin nicht schlafen */
static bool     cold_boot;

static uint32_t now_ms() { return rtc_base_ms + millis(); }

static void stay_awake(uint32_t ms) {
  if ((int32_t)(millis() + ms - awake_until) > 0) awake_until = millis() + ms;
}

static void sleep_now() {
  digitalWrite(SS_GPIO_VALVE, LOW);       /* R23 hält das Gate im Schlaf unten */
  Serial.printf("Tiefschlaf %u s\n", SLEEP_S);
  Serial.flush();
  rtc_base_ms += millis() + SLEEP_S * 1000UL;
  esp_sleep_enable_timer_wakeup(SLEEP_S * 1000000ULL);
  esp_sleep_enable_ext1_wakeup(1ULL << SS_GPIO_BUTTON, ESP_EXT1_WAKEUP_ANY_LOW);
  esp_deep_sleep_start();
}
#else
static uint32_t now_ms() { return millis(); }
#endif

/* ------------------------------------------------------------ Einstellungen */
static void cfg_load() {
  ss_cfg_default(&cfg);
  cfg.lower_mm = prefs.getUShort("lower", cfg.lower_mm);
  cfg.upper_mm = prefs.getUShort("upper", cfg.upper_mm);
  cfg.auto_on = prefs.getBool("auto", cfg.auto_on);
  cfg.max_run_s = prefs.getUShort("maxrun", cfg.max_run_s);
  ss_cfg_sanitize(&cfg);
#if SS_SLEEPY
  if (!cold_boot) return;                 /* Referenz und Zustand liegen im RTC-Speicher */
#endif
  have_ref = prefs.getBytes("ref", ref, sizeof(ref)) == sizeof(ref);
}

static void cfg_save() {
  prefs.putUShort("lower", cfg.lower_mm);
  prefs.putUShort("upper", cfg.upper_mm);
  prefs.putBool("auto", cfg.auto_on);
  prefs.putUShort("maxrun", cfg.max_run_s);
}

static void calibrate_dry() {
  uint32_t acc[SS_STAGES] = {0};
  const int n = 8;
  for (int k = 0; k < n; k++) {
    uint32_t v[SS_STAGES];
    ss_sense_all(v);
    for (int i = 0; i < SS_STAGES; i++) acc[i] += (v[i] == SS_SENSE_TIMEOUT) ? 0 : v[i];
    delay(50);
  }
  for (int i = 0; i < SS_STAGES; i++) {
    ref[i] = acc[i] / n;
    wet[i] = false;
  }
  prefs.putBytes("ref", ref, sizeof(ref));
  have_ref = true;
  Serial.println("Trocken-Kalibrierung gespeichert");
}

/* ------------------------------------------------------------ Rückrufe aus dem Netz */
static void onValve(bool on) {
  ss_ctrl_manual(&ctrl, on, now_ms());
}

static void onAuto(bool on) {
  cfg.auto_on = on;
  ctrl.fault = SS_FAULT_NONE;
  cfg_dirty = true;
}

static void onLower(float v) {
  cfg.lower_mm = (uint16_t)(v + 0.5f);
  ss_cfg_sanitize(&cfg);
  cfg_dirty = true;
}

static void onUpper(float v) {
  cfg.upper_mm = (uint16_t)(v + 0.5f);
  ss_cfg_sanitize(&cfg);
  cfg_dirty = true;
}

/* ------------------------------------------------------------ Messung */
static void measure() {
  if (ss_button_pressed()) return;        /* E10 teilt sich den Pin mit JP1 PAIR */
  uint8_t timeouts = ss_sense_all(raw);
  if (ss_button_pressed()) return;
  if (!have_ref) calibrate_dry();         /* erster Start: trocken annehmen */
  for (int i = 0; i < SS_STAGES; i++) {
    bool w = raw[i] != SS_SENSE_TIMEOUT && ss_stage_wet(raw[i], ref[i], wet[i]);
    /* Referenz langsam nachführen, nur im Trockenen */
    if (!w && raw[i] != SS_SENSE_TIMEOUT) {
      if (raw[i] < ref[i]) ref[i] = (ref[i] * 7 + raw[i]) / 8;
      else ref[i] += (raw[i] - ref[i]) / 64;
    }
    wet[i] = w;
  }
  bool gap;
  uint8_t steps = ss_level_steps(wet, &gap);
  level_mm = (timeouts || gap) ? -1 : (int16_t)(steps * SS_STEP_MM);
}

/* ------------------------------------------------------------ Netz */
static bool net_connected() {
#if SS_ZIGBEE
  return Zigbee.connected();
#else
  return Matter.isDeviceCommissioned();
#endif
}

static void net_leave() {                 /* Netz verlassen, startet neu */
#if SS_ZIGBEE
  Zigbee.factoryReset();
#else
  Matter.decommission();
  delay(500);
  ESP.restart();
#endif
}

static void net_pairing_info() {
#if !SS_ZIGBEE
  if (Matter.isDeviceCommissioned()) return;
  Serial.printf("Matter-Code: %s\n", Matter.getManualPairingCode().c_str());
  Serial.printf("QR-Code: %s\n", Matter.getOnboardingQRCodeUrl().c_str());
#endif
}

static void publish() {
#if SS_ZIGBEE
  if (!Zigbee.connected()) return;
  zbLevel.setAnalogInput(level_mm < 0 ? 0 : level_mm);
  zbLevel.reportAnalogInput();
  zbValve.setState(ctrl.valve);
  zbAuto.setState(cfg.auto_on);
  zbFault.setBinaryInput(ctrl.fault != SS_FAULT_NONE);
  zbFault.reportBinaryInput();
#else
  /* Matter: Attribute lokal setzen, der Controller abonniert sie */
  if (level_mm >= 0) mtLevel.setHumidity(100.0 * level_mm / SS_MAX_MM);
  mtValve.setState(ctrl.valve);
  mtAuto.setOnOff(cfg.auto_on);
  mtFault.setContact(ctrl.fault == SS_FAULT_NONE);
#endif
#if SS_SLEEPY
  rep_level = level_mm;
  rep_valve = ctrl.valve;
  rep_auto = cfg.auto_on;
  rep_fault = ctrl.fault;
  last_report_ms = now_ms();
  stay_awake(AWAKE_MS);
#endif
}

/* ------------------------------------------------------------ Taster */
static bool btn_down = false;              /* Endgerät: beim Wecken durch PAIR schon gedrückt */

static void button_task() {
  static uint32_t down_since = 0;
  bool &down = btn_down;
  bool p = ss_button_pressed();
  uint32_t now = millis();
  if (p && !down) { down = true; down_since = now; }
  if (!p && down) {
    down = false;
    uint32_t held = now - down_since;
    if (held >= BTN_RESET_MS) {
      Serial.println("Werksreset");
      prefs.clear();
      net_leave();                        /* startet neu */
    } else if (held >= BTN_REJOIN_MS) {
      Serial.println("Netz verlassen, neu pairen");
      net_leave();
    } else if (held >= BTN_CALIBRATE_MS) {
      calibrate_dry();
    } else if (held >= 50) {
#if SS_SLEEPY
      stay_awake(WINDOW_S * 1000UL);
#endif
#if SS_ZIGBEE
      if (Zigbee.connected()) report_now = true;
      else ESP.restart();                 /* Netzsuche neu starten */
#else
      report_now = true;
      net_pairing_info();
#endif
    }
  }
}

/* ------------------------------------------------------------ USB-Konsole */
static void serial_task() {
  static char line[40];
  static uint8_t n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') {
      if (n < sizeof(line) - 1) line[n++] = c;
      continue;
    }
    if (n == 0) continue;
    line[n] = 0;
    n = 0;
    char cmd[12] = "";
    long v = -1;
    sscanf(line, "%11s %ld", cmd, &v);
    if (!strcmp(cmd, "unten") && v > 0)       { cfg.lower_mm = v; ss_cfg_sanitize(&cfg); cfg_dirty = true; }
    else if (!strcmp(cmd, "oben") && v > 0)   { cfg.upper_mm = v; ss_cfg_sanitize(&cfg); cfg_dirty = true; }
    else if (!strcmp(cmd, "laufzeit") && v > 0) { cfg.max_run_s = v; ss_cfg_sanitize(&cfg); cfg_dirty = true; }
    else if (!strcmp(cmd, "auto") && v >= 0)  { cfg.auto_on = v; ctrl.fault = SS_FAULT_NONE; cfg_dirty = true; }
    else if (!strcmp(cmd, "status"))          { net_pairing_info(); }
    else {
      Serial.println("Befehle: unten <mm>, oben <mm>, laufzeit <s>, auto 0|1, status");
      continue;
    }
    Serial.printf("Schwellen %u/%u mm, Laufzeit %u s, Auto %s, Netz %s\n", cfg.lower_mm, cfg.upper_mm,
                  cfg.max_run_s, cfg.auto_on ? "an" : "aus", net_connected() ? "ja" : "nein");
  }
}

/* ------------------------------------------------------------ Setup / Loop */
void setup() {
  Serial.begin(115200);                   /* USB Serial/JTAG, nicht UART0 (GPIO23/24 sind Stufen) */
  pinMode(SS_GPIO_VALVE, OUTPUT);
  digitalWrite(SS_GPIO_VALVE, LOW);
  ss_sense_begin();
  prefs.begin("sumpsense", false);
#if SS_SLEEPY
  esp_sleep_wakeup_cause_t why = esp_sleep_get_wakeup_cause();
  cold_boot = why != ESP_SLEEP_WAKEUP_TIMER && why != ESP_SLEEP_WAKEUP_EXT1;
  if (cold_boot) {                        /* Strom an oder Reset: RTC-Zustand neu */
    rtc_base_ms = 0;
    memset(&ctrl, 0, sizeof(ctrl));
    memset(wet, 0, sizeof(wet));
    level_mm = -1;
    rep_level = -2;
  }
#endif
  cfg_load();
#if SS_SLEEPY
  /* Erst messen und regeln, Funk nur wenn nötig */
  bool pressed = why == ESP_SLEEP_WAKEUP_EXT1 || ss_button_pressed();
  if (!pressed) {
    measure();
    digitalWrite(SS_GPIO_VALVE, ss_ctrl_step(&ctrl, &cfg, level_mm, now_ms()) ? HIGH : LOW);
  }
  bool changed = level_mm != rep_level || ctrl.valve != rep_valve || cfg.auto_on != rep_auto || ctrl.fault != rep_fault;
  bool due = now_ms() - last_report_ms >= HEARTBEAT_MS;
  if (!cold_boot && !pressed && !ctrl.valve && !changed && !due) sleep_now();
  if (cold_boot || pressed) stay_awake(WINDOW_S * 1000UL);
  if (pressed) {
    btn_down = ss_button_pressed();       /* noch gehalten: Haltezeit läuft ab Wecken */
    if (!btn_down) report_now = true;     /* schon losgelassen: wie kurz gedrückt */
  }
#endif

#if SS_ZIGBEE
  zbLevel.setManufacturerAndModel("SumpSense", "SumpSense-16s");
  zbLevel.setVersion(1);
#if SS_SLEEPY
  zbLevel.setPowerSource(ZB_POWER_SOURCE_BATTERY);
#else
  zbLevel.setPowerSource(ZB_POWER_SOURCE_MAINS);
#endif
  zbLevel.addAnalogInput();
  zbLevel.setAnalogInputDescription("Wasserstand");
  zbLevel.setAnalogInputResolution(SS_STEP_MM);
  zbLevel.setAnalogInputMinMax(0, SS_MAX_MM);
  // Hardware-Version und Image-Typ je Platine, damit OTA nur passende Images annimmt
#if SS_SLEEPY
  /* kein OTA: das Endgerät schläft zu viel, Update über USB */
#elif SS_BOARD == 2
  zbLevel.addOTAClient(FW_VERSION, FW_VERSION, 2, 0x1001, 0x1012);
#else
  zbLevel.addOTAClient(FW_VERSION, FW_VERSION, 1, 0x1001, 0x1011);
#endif

  zbValve.setManufacturerAndModel("SumpSense", "SumpSense-16s");
  zbValve.onPowerOutletChange(onValve);
  zbAuto.setManufacturerAndModel("SumpSense", "SumpSense-16s");
  zbAuto.onPowerOutletChange(onAuto);

  zbLower.setManufacturerAndModel("SumpSense", "SumpSense-16s");
  zbLower.addAnalogOutput();
  zbLower.setAnalogOutputDescription("Untere Schwelle");
  zbLower.setAnalogOutputResolution(SS_STEP_MM);
  zbLower.setAnalogOutputMinMax(SS_STEP_MM, SS_MAX_MM);
  zbLower.onAnalogOutputChange(onLower);

  zbUpper.setManufacturerAndModel("SumpSense", "SumpSense-16s");
  zbUpper.addAnalogOutput();
  zbUpper.setAnalogOutputDescription("Obere Schwelle");
  zbUpper.setAnalogOutputResolution(SS_STEP_MM);
  zbUpper.setAnalogOutputMinMax(SS_STEP_MM, SS_MAX_MM);
  zbUpper.onAnalogOutputChange(onUpper);

  zbFault.setManufacturerAndModel("SumpSense", "SumpSense-16s");
  zbFault.addBinaryInput();
  zbFault.setBinaryInputDescription("Stoerung");

  Zigbee.addEndpoint(&zbLevel);
  Zigbee.addEndpoint(&zbValve);
  Zigbee.addEndpoint(&zbAuto);
  Zigbee.addEndpoint(&zbLower);
  Zigbee.addEndpoint(&zbUpper);
  Zigbee.addEndpoint(&zbFault);

#if SS_SLEEPY
  esp_zb_cfg_t zcfg = ZIGBEE_DEFAULT_ED_CONFIG();
  zcfg.nwk_cfg.zed_cfg.ed_timeout = ESP_ZB_ED_AGING_TIMEOUT_256MIN;  /* Parent vergisst uns nicht zwischen zwei Heartbeats */
  zcfg.nwk_cfg.zed_cfg.keep_alive = 500;  /* Poll-Abstand, solange wach */
  Zigbee.setRxOnWhenIdle(false);          /* schlafendes Endgerät, Parent puffert */
  Zigbee.setTimeout(cold_boot ? 30000 : JOIN_TIMEOUT_MS);
  if (!Zigbee.begin(&zcfg, false)) {
    Serial.println("Kein Zigbee-Netz, nächster Versuch beim Heartbeat");
    last_report_ms = now_ms();            /* nicht bei jedem Wecken neu suchen */
    rep_level = level_mm;
    rep_valve = ctrl.valve;
    rep_auto = cfg.auto_on;
    rep_fault = ctrl.fault;
    if (!btn_down) sleep_now();
  }
  report_now = true;
  stay_awake(AWAKE_MS);
#else
  if (!Zigbee.begin(ZIGBEE_ROUTER)) {
    Serial.println("Zigbee-Start fehlgeschlagen, Neustart");
    delay(1000);
    ESP.restart();
  }
#endif
  /* Startwerte der Schwellen ins Netz geben */
  zbLower.setAnalogOutput(cfg.lower_mm);
  zbUpper.setAnalogOutput(cfg.upper_mm);
  zbAuto.setState(cfg.auto_on);
#if !SS_SLEEPY
  zbLevel.setAnalogInputReporting(1, 300, SS_STEP_MM - 1);
#endif
#else  /* Thread / Matter */
  Matter.selectNetwork(MATTER_NETWORK_THREAD);  /* Inbetriebnahme per BLE */
  mtLevel.begin(0.0);
  mtValve.begin();
  mtValve.onChange(onValve);
  mtAuto.begin(cfg.auto_on);
  mtAuto.onChange([](bool on) { onAuto(on); return true; });
  mtFault.begin();
  mtFault.setContact(true);
  Matter.setVendorName("SumpSense");
  Matter.setProductName("SumpSense-16s");
  Matter.begin();
  if (!Matter.isStackStarted()) {
    Serial.println("Matter-Start fehlgeschlagen, Neustart");
    delay(1000);
    ESP.restart();
  }
  net_pairing_info();
#endif
}

void loop() {
  static uint32_t last_measure = 0, last_publish = 0;
  static bool last_valve = ctrl.valve, last_auto = cfg.auto_on;
  static ss_fault_t last_fault = ctrl.fault;
  uint32_t now = millis();

  button_task();
  serial_task();
#if !SS_ZIGBEE
  matterRestartIfNoFabric();
#endif

  if (now - last_measure >= MEASURE_MS) {
    last_measure = now;
    measure();
    bool v = ss_ctrl_step(&ctrl, &cfg, level_mm, now_ms());
    digitalWrite(SS_GPIO_VALVE, v ? HIGH : LOW);
    Serial.printf("Stand %d mm, Ventil %s, Auto %s, Schwellen %u/%u, Fehler %d\n",
                  level_mm, v ? "auf" : "zu", cfg.auto_on ? "an" : "aus",
                  cfg.lower_mm, cfg.upper_mm, ctrl.fault);
  }

  if (cfg_dirty) {
    cfg_dirty = false;
    cfg_save();
#if SS_SLEEPY
    stay_awake(AWAKE_MS);
#endif
#if SS_ZIGBEE
    if (Zigbee.connected()) {               /* bereinigte Werte zurückmelden */
      zbLower.setAnalogOutput(cfg.lower_mm);
      zbUpper.setAnalogOutput(cfg.upper_mm);
      zbLower.reportAnalogOutput();
      zbUpper.reportAnalogOutput();
    }
#endif
    report_now = true;
  }

  bool changed = ctrl.valve != last_valve || cfg.auto_on != last_auto || ctrl.fault != last_fault;
  if (changed || report_now || now - last_publish >= 60000) {
    last_valve = ctrl.valve;
    last_auto = cfg.auto_on;
    last_fault = ctrl.fault;
    report_now = false;
    last_publish = now;
    publish();
  }
#if SS_SLEEPY
  /* schlafen, sobald nichts mehr läuft: Ventil zu, Taster los, Wachzeit vorbei */
  if (!ctrl.valve && !btn_down && !report_now && (int32_t)(millis() - awake_until) >= 0) sleep_now();
#endif
  delay(20);
}
