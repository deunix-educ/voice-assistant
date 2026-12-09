"""Vérifie que le brochage de la carte (design.py) est celui du firmware (firmware/include/pins_esp32_s3_mini.h)."""
import os
import re
import sys

import design as D

H = os.path.join(os.path.dirname(__file__), "..", "..", "firmware", "include", "pins_esp32_s3_mini.h")
fw = {m.group(1): int(m.group(2)) for m in re.finditer(r"constexpr int (PIN_\w+)\s*=\s*(\d+);", open(H).read())}
expect = {"PIN_MIC_SCK": "MIC_SCK", "PIN_MIC_WS": "MIC_WS", "PIN_MIC_SD": "MIC_SD",
          "PIN_AMP_BCLK": "AMP_BCLK", "PIN_AMP_LRC": "AMP_LRC", "PIN_AMP_DIN": "AMP_DIN",
          "PIN_BUTTON_PTT": "PTT", "PIN_STATUS_LED": "LED_STATUS", "PIN_DEMO_LIGHT": "LED_DEMO",
          "PIN_FP_RX": "FP_SENSOR_TX", "PIN_FP_TX": "FP_SENSOR_RX", "PIN_FP_TOUCH": "FP_TOUCH"}
net_of_gpio = {int(n[4:]): net for _, n, net in D.ESP_LEFT + D.ESP_RIGHT if n.startswith("GPIO") and net}
bad = 0
for const, net in expect.items():
    gpio = fw[const]
    ok = net_of_gpio.get(gpio) == net
    bad += not ok
    print(f"{'ok ' if ok else 'ERR'} {const} = GPIO {gpio} -> carte : {net_of_gpio.get(gpio)} (attendu {net})")
free = sorted(set(net_of_gpio) - set(fw[c] for c in expect))
print("GPIO câblés non référencés par le firmware :", free or "aucun")
sys.exit(1 if bad else 0)
