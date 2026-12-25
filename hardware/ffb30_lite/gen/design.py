"""FFB30 Lite: every part and every connection of the board, in one place.

P(ref, "Lib:Symbol", value, footprint, MPN, LCSC, price_usd, {pin: net})
Pins not listed are deliberately unconnected.
"""
parts = []
def P(ref, sym, value, fp, mpn, lcsc, price, pins, block):
    parts.append(dict(ref=ref, sym=sym, value=value, fp=fp, mpn=mpn, lcsc=lcsc, price=price,
                      pins={str(k): v for k, v in pins.items()}, block=block))
R0, C0, C8 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric"
RES = {"10R":("0603WAF100JT5E","C22859"),"100R":("0603WAF1000T5E","C22775"),"1k":("0603WAF1001T5E","C21190"),
       "2.2k":("0603WAF2201T5E","C4190"),"5.1k":("0603WAF5101T5E","C23186"),"10k":("0603WAF1002T5E","C25804"),
       "39k":("0603WAF3902T5E","C23153"),"56k":("0603WAF5602T5E","C23206"),"100k":("0603WAF1003T5E","C25803"),
       "150k":("0603WAF1503T5E","C22807"),"120R":("0603WAF1200T5E","C22787"),"2k":("0603WAF2001T5E","C22975")}
CAP = {"15pF":("CL10C150JB8NNNC","C1644",C0,.005),"1nF":("CL10B102KB8NNNC","C1588",C0,.005),
       "100nF":("CC0603KRX7R9BB104","C14663",C0,.005),"1uF 50V":("CL10A105KB8NNNC","C15849",C0,.012),
       "2.2uF":("CL10A225KO8NNNC","C23630",C0,.012),"10uF 25V":("CL21A106KAYNNNE","C15850",C8,.02),
       "22uF 25V":("CL21A226MAQNNNE","C45783",C8,.04),
       "100nF 100V":("CL21B104KCFNNNE","C28233",C8,.0123)}
_n = {"R": 0, "C": 0}
where = {}   # tag -> ref, so the layout script can find parts by purpose
def R(tag, val, a, b, block):
    _n["R"] += 1; ref = "R%d" % _n["R"]; where[("r." if tag in ("tm", "tmot", "cf1", "cf2", "cf3") else "") + tag] = ref
    P(ref, "Device:R", val, R0, *RES[val], .003, {1: a, 2: b}, block)
def C(tag, val, a, b, block):
    _n["C"] += 1; ref = "C%d" % _n["C"]; where[tag] = ref
    m = CAP[val]; P(ref, "Device:C", val, m[2], m[0], m[1], m[3], {1: a, 2: b}, block)

# ---------------- microcontroller ----------------
B = "Microcontroller"
P("U1", "MCU_ST_STM32F4:STM32F405RGTx", "STM32F405RGT6", "Package_QFP:LQFP-64_10x10mm_P0.5mm", "STM32F405RGT6", "C15742", 7.16, {
  1:"3V3",13:"3V3",19:"3V3",32:"3V3",48:"3V3",64:"3V3",12:"GND",18:"GND",63:"GND",28:"GND",31:"VCAP1",47:"VCAP2",
  5:"OSC_IN",6:"OSC_OUT",7:"NRST",60:"BOOT0",
  8:"CURR1",9:"CURR2",10:"CURR3",11:"VIN_SENS",14:"SENS1",15:"SENS2",16:"SENS3",17:"TEMP_MOS",24:"TEMP_MOTOR",
  41:"H1",42:"H2",43:"H3",34:"L1",35:"L2",36:"L3",37:"HALL1",38:"HALL2",39:"HALL3",
  29:"UART_TX",30:"UART_RX",44:"USB_DM",45:"USB_DP",46:"SWDIO",49:"SWCLK",57:"LED_G",59:"LED_R",61:"CAN_RX"}, B)
for i, t in enumerate(("vbat", "vdda", "vdd19", "vdd32", "vdd48", "vdd64")): C(t, "100nF", "3V3", "GND", B)
C("vdda1u", "1uF 50V", "3V3", "GND", B); C("bulk33", "10uF 25V", "3V3", "GND", B)
C("vcap1", "2.2uF", "VCAP1", "GND", B); C("vcap2", "2.2uF", "VCAP2", "GND", B)
P("Y1", "Device:Crystal", "8MHz", "Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm", "X50328MSB2GI", "C115962", .247, {1:"OSC_IN",2:"OSC_OUT"}, B)
C("osc1", "15pF", "OSC_IN", "GND", B); C("osc2", "15pF", "OSC_OUT", "GND", B)
C("nrst", "100nF", "NRST", "GND", B); R("boot", "10k", "BOOT0", "GND", B); R("canrx", "10k", "3V3", "CAN_RX", B)
P("D1", "Device:LED", "red", "LED_SMD:LED_0603_1608Metric", "KT-0603R", "C2286", .008, {1:"LED_GK",2:"LED_G"}, B)
P("D2", "Device:LED", "red", "LED_SMD:LED_0603_1608Metric", "KT-0603R", "C2286", .008, {1:"LED_RK",2:"LED_R"}, B)
R("ledg", "1k", "LED_GK", "GND", B); R("ledr", "1k", "LED_RK", "GND", B)

# ---------------- three half bridges ----------------
for n in "123":
    B = "Half bridge " + n; k = int(n)
    P("U%d" % (1+k), "Driver_FET:IR2101", "EG2132", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "EG2132", "C480660", .153,
      {1:"12V",2:"H"+n,3:"L"+n,4:"GND",5:"LO"+n,6:"PH"+n,7:"HO"+n,8:"VB"+n}, B)
    C("drv" + n, "1uF 50V", "12V", "GND", B); C("boot" + n, "1uF 50V", "VB" + n, "PH" + n, B)
    P("D%d" % (2+k), "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "1N4148W", "C81598", .012, {1:"VB" + n, 2:"VBD" + n}, B)
    R("rboot" + n, "10R", "12V", "VBD" + n, B)
    fet = ("Transistor_FET:BSC040N08NS5", "HYG053N10NS1C2", "Package_TO_SOT_SMD:TDSON-8-1", "HYG053N10NS1C2", "C2986239", .366)
    P("Q%d" % (2*k-1), *fet, {1:"PH"+n,2:"PH"+n,3:"PH"+n,4:"GH"+n,5:"VBAT"}, B)
    P("Q%d" % (2*k), *fet, {1:"SRC"+n,2:"SRC"+n,3:"SRC"+n,4:"GL"+n,5:"PH"+n}, B)
    R("gh" + n, "10R", "HO" + n, "GH" + n, B); R("gl" + n, "10R", "LO" + n, "GL" + n, B)
    R("pdh" + n, "100k", "GH" + n, "PH" + n, B); R("pdl" + n, "100k", "GL" + n, "GND", B)
    for j in "abcd":         # four cheap 0.1 ohm resistors side by side make one 0.025 ohm shunt
        P("RS" + n + str("abcd".index(j) + 1), "Device:R", "100mR", "Resistor_SMD:R_1206_3216Metric", "1206W4F100LT5E", "C25334", .007, {1:"SRC"+n,2:"GND"}, B)
        C("bus" + n + j, "100nF 100V", "VBAT", "GND", B)
    P("NT" + n, "Device:NetTie_2", "kelvin tie", "NetTie:NetTie-2_SMD_Pad0.5mm", "", "", 0, {1:"GND",2:"SNSP"+n}, B)
    R("cf" + n, "100R", "AMP" + n, "CURR" + n, B); C("cf" + n, "1nF", "CURR" + n, "GND", B)
    R("svh" + n, "39k", "PH" + n, "SENS" + n, B); R("svl" + n, "2.2k", "SENS" + n, "GND", B); C("sv" + n, "1nF", "SENS" + n, "GND", B)
    P("J%d" % k, "Mechanical:MountingHole_Pad", "PHASE " + n, "MountingHole:MountingHole_3.2mm_M3_Pad", "", "", 0, {1:"PH"+n}, B)

# ---------------- current amplifiers ----------------
# output = half supply + 5 x (ground side of the shunt - transistor side)
B = "Current amplifiers"
for u, pn in (("U5", {1:"AMP1",2:"INN1",3:"INP1",4:"GND",5:"INP2",6:"INN2",7:"AMP2",8:"3V3"}), ("U6", {1:"AMP3",2:"INN3",3:"INP3",4:"GND",5:"VHALF",6:"VREF",7:"VREF",8:"3V3"})):
    P(u, "ffb30:MCP6002", "MCP6002", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "MCP6002T-I/SN", "C7377", .289, pn, B)
    C("amp" + u, "100nF", "3V3", "GND", B)
for n in "123":
    R("inp" + n, "2k", "SNSP" + n, "INP" + n, B); R("ofs" + n, "10k", "VREF", "INP" + n, B)
    R("inn" + n, "2k", "SRC" + n, "INN" + n, B); R("fb" + n, "10k", "INN" + n, "AMP" + n, B)
R("refh", "10k", "3V3", "VHALF", B); R("refl", "10k", "VHALF", "GND", B); C("ref", "100nF", "VHALF", "GND", B)

# ---------------- battery input and supplies ----------------
B = "Power input and supplies"
P("J4", "Mechanical:MountingHole_Pad", "BATT +", "MountingHole:MountingHole_3.2mm_M3_Pad", "", "", 0, {1:"VBAT"}, B)
P("J5", "Mechanical:MountingHole_Pad", "BATT -", "MountingHole:MountingHole_3.2mm_M3_Pad", "", "", 0, {1:"GND"}, B)
for i in "12":
    P("CB" + i, "Device:C_Polarized", "330uF 63V", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "330uF 63V 105C, 10mm wide, 5mm pin spacing", "", 0, {1:"VBAT",2:"GND"}, B)
R("vinh", "39k", "VBAT", "VIN_SENS", B); R("vinl", "2.2k", "VIN_SENS", "GND", B); C("vin", "100nF", "VIN_SENS", "GND", B)
# 12 V for the gate drivers only (about 20 mA). The two 470 ohm resistors take part of the heat and the plug-in surge.
for i in "12": P("RD" + i, "Device:R", "470R", "Resistor_SMD:R_0805_2012Metric", "0805W8F4700T5E", "C17710", .003, {1:"VBAT",2:"VIN12"}, B)
C("in12", "100nF 100V", "VIN12", "GND", B)
P("U7", "Regulator_Linear:LM317_TO-252", "LM317", "Package_TO_SOT_SMD:TO-252-2", "LM317AG-TN3-R", "C75510", .214, {1:"ADJ",2:"12V",3:"VIN12"}, B)
R("adjh", "120R", "12V", "ADJ", B); R("adjl1", "2k", "ADJ", "GND", B); R("adjl2", "2k", "ADJ", "GND", B); C("o12", "10uF 25V", "12V", "GND", B)
# 5 V comes from the USB cable or from the Teensy; the diodes keep the two apart
P("D6", "Device:D_Schottky", "SS14", "Diode_SMD:D_SMA", "SS14", "C2480", .019, {1:"5V",2:"VBUS"}, B)
P("D7", "Device:D_Schottky", "SS14", "Diode_SMD:D_SMA", "SS14", "C2480", .019, {1:"5V",2:"5V_T"}, B)
P("U8", "Regulator_Linear:AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2", "AMS1117-3.3", "C6186", .201, {1:"GND",2:"3V3",3:"5V"}, B)
C("ldoi", "10uF 25V", "5V", "GND", B); C("ldoo", "22uF 25V", "3V3", "GND", B)

# ---------------- sensors and connectors (bare holes, 2.54 mm) ----------------
B = "Connectors and sensing"
P("D8", "Device:D", "1N4148W (temperature)", "Diode_SMD:D_SOD-123", "1N4148W", "C81598", .012, {1:"GND",2:"TEMP_MOS"}, B)
R("tm", "10k", "3V3", "TEMP_MOS", B); C("tm", "100nF", "TEMP_MOS", "GND", B)
HDR = "Connector_PinHeader_2.54mm:PinHeader_1x0%d_P2.54mm_Vertical"
P("J6", "Connector_Generic:Conn_01x06", "HALL / ENCODER", HDR % 6, "", "", 0, {1:"5V",2:"TEMP_MOTOR",3:"HX1",4:"HX2",5:"HX3",6:"GND"}, B)
R("tmot", "10k", "3V3", "TEMP_MOTOR", B); C("tmot", "100nF", "TEMP_MOTOR", "GND", B)
for n in "123":
    R("hpu" + n, "2.2k", "3V3", "HX" + n, B); R("hs" + n, "100R", "HX" + n, "HALL" + n, B); C("h" + n, "1nF", "HALL" + n, "GND", B)
P("J7", "Connector_Generic:Conn_01x04", "UART to Teensy", HDR % 4, "", "", 0, {1:"5V_T",2:"GND",3:"TX_OUT",4:"RX_IN"}, B)
R("txs", "100R", "UART_TX", "TX_OUT", B); R("rxs", "100R", "RX_IN", "UART_RX", B); R("rxpu", "10k", "3V3", "UART_RX", B)
P("J8", "Connector_Generic:Conn_01x04", "USB cable", HDR % 4, "", "", 0, {1:"VBUS",2:"USB_DM",3:"USB_DP",4:"GND"}, B)
C("vbus", "1uF 50V", "VBUS", "GND", B)
P("J9", "Connector_Generic:Conn_01x04", "SWD", HDR % 4, "", "", 0, {1:"3V3",2:"SWDIO",3:"SWCLK",4:"GND"}, B)
P("JP1", "Connector_Generic:Conn_01x02", "BOOT", HDR % 2, "", "", 0, {1:"3V3",2:"BOOT0"}, B)

DNP = {"J6", "J7", "J8", "J9", "JP1", "CB1", "CB2"}       # bare holes; the owner solders CB1, CB2 and the cables
HAND = set()
NOT_PARTS = {"NT1","NT2","NT3","J1","J2","J3","J4","J5"}  # copper features, not components
