// =============================================================================
//  HoverboardDriver.h  -  drives a hoverboard hub motor through a hoverboard
//  mainboard running the open-source FOC firmware in TORQUE mode.
// =============================================================================
//
//  How it works (see docs/hoverboard-esc.md for the full story):
//   * The hoverboard mainboard is a complete brushless motor controller
//     ("ESC"): 6 power transistors per motor, current sensors and an STM32
//     (or GD32) chip. Its stock firmware only knows "balance a person", so we
//     flash it with EFeru's hoverboard-firmware-hack-FOC.
//   * That firmware does the hard part: it reads the motor's 3 hall sensors
//     and runs "field oriented control" (FOC) 16,000 times a second, so the
//     motor current (= torque) follows the number we send.
//   * The Teensy just sends "push with X % of the current limit" over a
//     3-wire serial cable (TX, RX, GND) every 2 ms. That is this class.
//
//  Safety:
//   * The board itself stops the motor if no valid message arrives for
//     SERIAL_TIMEOUT (we set it to 100 ms in the board's config.h). So an
//     unplugged cable, a crashed Teensy or a Teensy being re-programmed all
//     end with the motor switched off, without any extra wiring.
//   * emergencyStop() is called from a timer interrupt. Writing to the serial
//     port from inside an interrupt is not safe if the main loop was halfway
//     through writing too, so here it only stops sending. The board's own
//     100 ms timeout then cuts the motor.
// =============================================================================
#pragma once
#include <Arduino.h>

#include "HoverboardProtocol.h"
#include "MotorDriver.h"
#include "config.h"

class HoverboardDriver : public MotorDriver {
 public:
  HoverboardDriver(HardwareSerial& port, uint32_t baud, bool invert)
      : port_(port), baud_(baud), invert_(invert) {}

  void begin() override {
    torque_ = 0;
    stopped_ = false;
    port_.begin(baud_);
    sendNow(0);  // tell the board "no force" straight away
  }

  void setTorque(float t) override {
    if (t > 1.0f) t = 1.0f;
    if (t < -1.0f) t = -1.0f;
    torque_ = t;
    stopped_ = false;
    // The board only acts on a new command every 5 ms, so sending every 2 ms
    // is plenty and keeps the cable well below its 115200 baud limit.
    if (sinceSend_ >= HOVERBOARD_SEND_INTERVAL_US) sendNow(invert_ ? -t : t);
  }

  void emergencyStop() override {
    // Interrupt-safe: only flags. update()/setTorque() won't send forces
    // until the main loop asks again, and the board times out by itself.
    stopped_ = true;
    torque_ = 0;
  }

  float torque() const override { return torque_; }

  // Read whatever feedback bytes have arrived. Called every loop pass.
  void update() override {
    while (port_.available() > 0) {
      if (parser_.push((uint8_t)port_.read())) lastFeedbackMs_ = millis();
    }
  }

  void printInfo() override {
    const hoverboard::Feedback& f = parser_.latest();
    bool linkOk = parser_.goodCount() > 0 && millis() - lastFeedbackMs_ < 200;
    Serial.printf("Hoverboard board: %s (%lu good / %lu bad messages)\n",
                  linkOk ? "talking" : "NO REPLY (check TX/RX/GND and that it is on)",
                  (unsigned long)parser_.goodCount(), (unsigned long)parser_.badCount());
    if (parser_.goodCount() > 0) {
      Serial.printf("  battery %.2f V, board %.1f C, motor %d rpm, command %d/1000\n",
                    f.batteryVx100 / 100.0f, f.boardTempCx10 / 10.0f, f.speedLeftRpm, f.cmd1);
    }
  }

 private:
  void sendNow(float t) {
    if (stopped_) t = 0;
    uint8_t frame[hoverboard::COMMAND_SIZE];
    hoverboard::encodeCommand(t, frame);
    // Only write if it fits, so a full buffer can never make loop() wait.
    if (port_.availableForWrite() >= (int)sizeof(frame)) port_.write(frame, sizeof(frame));
    sinceSend_ = 0;
  }

  HardwareSerial& port_;
  uint32_t baud_;
  bool invert_;
  volatile float torque_ = 0;
  volatile bool stopped_ = false;
  elapsedMicros sinceSend_;
  hoverboard::FeedbackParser parser_;
  uint32_t lastFeedbackMs_ = 0;
};
