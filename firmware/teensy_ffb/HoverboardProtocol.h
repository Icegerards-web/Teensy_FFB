// =============================================================================
//  HoverboardProtocol.h  -  the bytes the Teensy and a hacked hoverboard board
//  send each other over a serial (UART) cable.
// =============================================================================
//
//  The hoverboard mainboard runs the open-source "hoverboard-firmware-hack-FOC"
//  (github.com/EFeru/hoverboard-firmware-hack-FOC) built with VARIANT_USART.
//  That firmware listens on its LEFT sensor cable for this 8-byte message:
//
//     start    0xABCD            "a new message begins here"
//     steer    int16  -1000..1000 (we use it as the LEFT motor's command,
//                                  because we build with TANK_STEERING)
//     speed    int16  -1000..1000 (the RIGHT motor; we leave it at 0)
//     checksum start ^ steer ^ speed  (^ = XOR: a cheap way to spot a
//                                      message that got garbled on the wire)
//
//  In TORQUE mode, +1000 means "push with the full current limit"
//  (I_MOT_MAX in the hoverboard's config.h, 15 A by default).
//
//  Every 5 ms the board answers with an 18-byte feedback message: the measured
//  speed of both motors (rpm), the battery voltage (x100) and the board
//  temperature (x10 degrees C).
//
//  Both messages are "little-endian": the low byte of each number goes first.
//  This file only turns numbers into bytes and back. It does not touch any
//  hardware, so it is tested on the PC (test/test_logic.cpp).
// =============================================================================
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace hoverboard {

constexpr uint16_t START_FRAME = 0xABCD;
constexpr size_t COMMAND_SIZE = 8;
constexpr size_t FEEDBACK_SIZE = 18;
constexpr int16_t COMMAND_MAX = 1000;

// Turn a torque in -1..+1 into the 8 bytes the board expects.
inline void encodeCommand(float torque, uint8_t out[COMMAND_SIZE]) {
  if (torque > 1.0f) torque = 1.0f;
  if (torque < -1.0f) torque = -1.0f;
  float scaled = torque * COMMAND_MAX;
  int16_t left = (int16_t)(scaled >= 0 ? scaled + 0.5f : scaled - 0.5f);
  int16_t right = 0;
  uint16_t checksum = (uint16_t)(START_FRAME ^ (uint16_t)left ^ (uint16_t)right);
  const uint16_t words[4] = {START_FRAME, (uint16_t)left, (uint16_t)right, checksum};
  for (int i = 0; i < 4; i++) {
    out[2 * i] = (uint8_t)(words[i] & 0xFF);
    out[2 * i + 1] = (uint8_t)(words[i] >> 8);
  }
}

struct Feedback {
  int16_t cmd1 = 0;          // the command the board is using (left)
  int16_t cmd2 = 0;          // (right)
  int16_t speedRightRpm = 0;
  int16_t speedLeftRpm = 0;
  int16_t batteryVx100 = 0;  // 3612 = 36.12 V
  int16_t boardTempCx10 = 0; // 254 = 25.4 C
  uint16_t cmdLed = 0;
};

// Collects feedback bytes one at a time. The stream can start in the middle
// of a message (e.g. the Teensy booted while the board was mid-send), so it
// first hunts for the 0xABCD start word, then collects the rest and only
// accepts the message if the checksum matches.
class FeedbackParser {
 public:
  // Feed one received byte. Returns true when a complete, valid message has
  // just arrived; read it with latest().
  bool push(uint8_t b) {
    if (count_ < 2) {
      // Still looking for the start word: CD then AB (low byte first).
      if (count_ == 0) {
        if (b == (START_FRAME & 0xFF)) buf_[count_++] = b;
      } else if (b == (START_FRAME >> 8)) {
        buf_[count_++] = b;
      } else {
        count_ = (b == (START_FRAME & 0xFF)) ? 1 : 0;
        buf_[0] = b;
      }
      return false;
    }
    buf_[count_++] = b;
    if (count_ < FEEDBACK_SIZE) return false;
    count_ = 0;

    uint16_t w[9];
    for (int i = 0; i < 9; i++) w[i] = (uint16_t)(buf_[2 * i] | (buf_[2 * i + 1] << 8));
    uint16_t sum = 0;
    for (int i = 0; i < 8; i++) sum ^= w[i];
    if (sum != w[8]) {
      bad_++;
      return false;
    }
    latest_.cmd1 = (int16_t)w[1];
    latest_.cmd2 = (int16_t)w[2];
    latest_.speedRightRpm = (int16_t)w[3];
    latest_.speedLeftRpm = (int16_t)w[4];
    latest_.batteryVx100 = (int16_t)w[5];
    latest_.boardTempCx10 = (int16_t)w[6];
    latest_.cmdLed = w[7];
    good_++;
    return true;
  }

  const Feedback& latest() const { return latest_; }
  uint32_t goodCount() const { return good_; }
  uint32_t badCount() const { return bad_; }

 private:
  uint8_t buf_[FEEDBACK_SIZE] = {};
  size_t count_ = 0;
  Feedback latest_;
  uint32_t good_ = 0, bad_ = 0;
};

}  // namespace hoverboard
