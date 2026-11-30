/*
 * SumpSense-16z, Thread-Variante: Matter-Gerät "Water Valve" (Valve
 * Configuration and Control). Die Arduino-Matter-Bibliothek bringt dafür
 * keinen fertigen Endpunkt mit, daher hier auf Basis von esp_matter.
 *
 * Auf/Zu aus dem Netz landen im Rückruf onChange(bool). Schaltet die
 * Firmware selbst (Automatik, Laufzeitgrenze), meldet setState() den
 * neuen Zustand ans Netz, ohne den Rückruf auszulösen.
 */
#ifndef SS_MATTER_VALVE_H
#define SS_MATTER_VALVE_H

#include <Matter.h>
#include <MatterEndPoint.h>
#include <app/clusters/valve-configuration-and-control-server/valve-configuration-and-control-cluster.h>
#include <app/clusters/valve-configuration-and-control-server/valve-configuration-and-control-delegate.h>

class MatterWaterValve : public MatterEndPoint,
                         public chip::app::Clusters::ValveConfigurationAndControl::Delegate {
public:
  using Cb = void (*)(bool open);

  bool begin() {
    using namespace esp_matter;
    if (!ensureMatterNode()) return false;
    endpoint::water_valve::config_t c;
    c.valve_configuration_and_control.current_state = nullable<uint8_t>(0);  /* zu */
    c.valve_configuration_and_control.target_state = nullable<uint8_t>(0);
    c.valve_configuration_and_control.delegate = static_cast<Delegate *>(this);
    endpoint_t *ep = endpoint::water_valve::create(node::get(), &c, ENDPOINT_FLAG_NONE, (void *)this);
    if (ep == nullptr) return false;
    setEndPointId(endpoint::get_id(ep));
    return true;
  }

  void onChange(Cb cb) { cb_ = cb; }

  /* Zustand von der Firmware aus melden */
  void setState(bool open) {
    if (getEndPointId() == 0 || open == open_) return;
    open_ = open;
    esp_matter::lock::ScopedChipStackLock lock(portMAX_DELAY);
    report(open);
  }

  bool attributeChangeCB(uint16_t, uint32_t, uint32_t, esp_matter_attr_val_t *) override { return true; }

  /* --- Delegate: Befehle aus dem Netz (laufen im Matter-Task, Stack gesperrt) --- */
  chip::app::DataModel::Nullable<chip::Percent> HandleOpenValve(chip::app::DataModel::Nullable<chip::Percent>) override {
    open_ = true;
    if (cb_) cb_(true);
    report(true);
    return chip::app::DataModel::NullNullable;
  }

  CHIP_ERROR HandleCloseValve() override {
    open_ = false;
    if (cb_) cb_(false);
    report(false);
    return CHIP_NO_ERROR;
  }

  void HandleRemainingDurationTick(uint32_t) override {}

private:
  void report(bool open) {
    using chip::app::Clusters::ValveConfigurationAndControl::ValveStateEnum;
    chip::app::Clusters::ValveConfigurationAndControl::UpdateCurrentState(
      getEndPointId(), open ? ValveStateEnum::kOpen : ValveStateEnum::kClosed);
  }

  Cb cb_ = nullptr;
  bool open_ = false;
};

#endif
