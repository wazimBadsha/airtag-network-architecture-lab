#include <Arduino.h>
#include <WiFi.h>
#include <BLEDevice.h>
#include <BLEAdvertising.h>
#include <BLEUUID.h>
#include <string>
#include <time.h>
#include <mbedtls/md.h>

static const char *WIFI_SSID = "REPLACE_WITH_WIFI_SSID";
static const char *WIFI_PASSWORD = "REPLACE_WITH_WIFI_PASSWORD";
static const char *SERVICE_UUID = "12345678-1234-5678-1234-56789abcdef0";
static const char *BEACON_SECRET_HEX = "REPLACE_WITH_64_HEX_CHAR_SECRET";
static constexpr uint32_t ROTATION_SECONDS = 300;
static uint8_t secret[32];
static int64_t activeSlot = -1;
static BLEAdvertising *advertising = nullptr;

bool parseSecret() {
  if (strlen(BEACON_SECRET_HEX) != 64 || String(BEACON_SECRET_HEX).startsWith("REPLACE")) {
    Serial.println("Set BEACON_SECRET_HEX to a random 32-byte hex secret before flashing.");
    return false;
  }
  for (size_t i = 0; i < 32; ++i) {
    char pair[3] = {BEACON_SECRET_HEX[i * 2], BEACON_SECRET_HEX[i * 2 + 1], 0};
    char *end = nullptr;
    long value = strtol(pair, &end, 16);
    if (end == pair || *end != '\0' || value < 0 || value > 255) return false;
    secret[i] = static_cast<uint8_t>(value);
  }
  return true;
}

bool makeEphemeralId(int64_t slot, uint8_t output[8]) {
  char slotText[24];
  snprintf(slotText, sizeof(slotText), "%lld", static_cast<long long>(slot));
  String message = String("airtag-lab:beacon:v1:") + String(slotText);
  uint8_t digest[32];
  const mbedtls_md_info_t *info = mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
  if (!info) return false;
  const int result = mbedtls_md_hmac(
      info, secret, sizeof(secret),
      reinterpret_cast<const unsigned char *>(message.c_str()),
      message.length(), digest
  );
  if (result != 0) return false;
  memcpy(output, digest, 8);
  memset(digest, 0, sizeof(digest));
  return true;
}

void advertiseSlot(int64_t slot) {
  uint8_t ephemeralId[8];
  if (!makeEphemeralId(slot, ephemeralId)) {
    Serial.println("Could not derive ephemeral identifier.");
    return;
  }
  BLEAdvertisementData data;
  data.setFlags(0x06);
  data.setCompleteServices(BLEUUID(SERVICE_UUID));
  data.setServiceData(BLEUUID(SERVICE_UUID),
      std::string(reinterpret_cast<char *>(ephemeralId), sizeof(ephemeralId)));
  advertising->stop();
  advertising->setAdvertisementData(data);
  advertising->start();
  activeSlot = slot;
  Serial.printf("Advertising rotated lab identifier for slot %lld\n", static_cast<long long>(slot));
  memset(ephemeralId, 0, sizeof(ephemeralId));
}

void setup() {
  Serial.begin(115200);
  if (!parseSecret() || String(WIFI_SSID).startsWith("REPLACE")) {
    Serial.println("Configure Wi-Fi credentials and beacon secret before flashing.");
    while (true) delay(1000);
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to Wi-Fi for time synchronization");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();

  configTime(0, 0, "pool.ntp.org", "time.google.com");
  Serial.println("Waiting for UTC time synchronization...");
  time_t now = time(nullptr);
  while (now < 1700000000) {
    delay(500);
    now = time(nullptr);
  }

  BLEDevice::init("BeaconLab");
  advertising = BLEDevice::getAdvertising();
  advertiseSlot(static_cast<int64_t>(now) / ROTATION_SECONDS);
}

void loop() {
  time_t now = time(nullptr);
  if (now > 1700000000) {
    int64_t slot = static_cast<int64_t>(now) / ROTATION_SECONDS;
    if (slot != activeSlot) advertiseSlot(slot);
  }
  delay(1000);
}
