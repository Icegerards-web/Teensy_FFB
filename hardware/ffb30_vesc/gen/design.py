"""FFB30: every part and every connection of the board, in one place.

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
       "150k":("0603WAF1503T5E","C22807")}
CAP = {"15pF":("CL10C150JB8NNNC","C1644",C0,.005),"1nF":("CL10B102KB8NNNC","C1588",C0,.005),
       "100nF":("CL10B104KB8NNNC","C1591",C0,.005),"1uF 50V":("CL10A105KB8NNNC","C15849",C0,.012),
       "2.2uF":("CL10A225KO8NNNC","C23630",C0,.012),"10uF 25V":("CL21A106KAYNNNE","C15850",C8,.02),
       "22uF 25V":("CL21A226MAQNNNE","C45783",C8,.04),
       "2.2uF 100V":("TCC1206X7R225K101HT","C7393990","Capacitor_SMD:C_1206_3216Metric",.08)}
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
P("U1", "MCU_ST_STM32F4:STM32F405RGTx", "STM32F405RGT6", "Package_QFP:LQFP-64_10x10mm_P0.5mm", "STM32F405RGT6", "C15742", 5.09, {
  1:"3V3",13:"3V3",19:"3V3",32:"3V3",48:"3V3",64:"3V3",12:"GND",18:"GND",63:"GND",28:"GND",31:"VCAP1",47:"VCAP2",
  5:"OSC_IN",6:"OSC_OUT",7:"NRST",60:"BOOT0",
  8:"CURR1",9:"CURR2",10:"CURR3",11:"VIN_SENS",14:"SENS1",15:"SENS2",16:"SENS3",17:"TEMP_MOS",24:"TEMP_MOTOR",
  41:"H1",42:"H2",43:"H3",34:"L1",35:"L2",36:"L3",37:"HALL1",38:"HALL2",39:"HALL3",
  29:"UART_TX",30:"UART_RX",44:"USB_DM",45:"USB_DP",46:"SWDIO",49:"SWCLK",57:"LED_G",59:"LED_R",61:"CAN_RX"}, B)
for i, t in enumerate(("vbat", "vdda", "vdd19", "vdd32", "vdd48", "vdd64")): C(t, "100nF", "3V3", "GND", B)
C("vdda1u", "1uF 50V", "3V3", "GND", B); C("bulk33", "10uF 25V", "3V3", "GND", B)
C("vcap1", "2.2uF", "VCAP1", "GND", B); C("vcap2", "2.2uF", "VCAP2", "GND", B)
P("Y1", "Device:Crystal", "8MHz", "Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm", "X50328MSB2GI", "C115962", .10, {1:"OSC_IN",2:"OSC_OUT"}, B)
C("osc1", "15pF", "OSC_IN", "GND", B); C("osc2", "15pF", "OSC_OUT", "GND", B)
C("nrst", "100nF", "NRST", "GND", B); R("boot", "10k", "BOOT0", "GND", B); R("canrx", "10k", "3V3", "CAN_RX", B)
P("D1", "Device:LED", "green", "LED_SMD:LED_0603_1608Metric", "19-217/GHC-YR1S2/3T", "C72043", .02, {1:"LED_GK",2:"LED_G"}, B)
P("D2", "Device:LED", "red", "LED_SMD:LED_0603_1608Metric", "KT-0603R", "C2286", .01, {1:"LED_RK",2:"LED_R"}, B)
R("ledg", "1k", "LED_GK", "GND", B); R("ledr", "1k", "LED_RK", "GND", B)

# ---------------- gate driver ----------------
B = "Gate driver"
P("U2", "ffb30:FD6288Q", "FD6288Q", "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm", "FD6288Q", "C328453", 1.15, {
  22:"H1",23:"H2",24:"H3",1:"L1",2:"L2",3:"L3",4:"12V",6:"GND",25:"GND",
  9:"LO3",10:"LO2",11:"LO1",12:"PH3",13:"HO3",14:"VB3",15:"PH2",16:"HO2",17:"VB2",18:"PH1",19:"HO1",20:"VB1"}, B)
C("drv10u", "10uF 25V", "12V", "GND", B); C("drv1u", "1uF 50V", "12V", "GND", B)
for n in "123":
    C("boot" + n, "1uF 50V", "VB" + n, "PH" + n, B)
    P("D%d" % (2 + int(n)), "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "1N4148W", "C81598", .01, {1:"VB" + n, 2:"VBD" + n}, B)
    R("rboot" + n, "10R", "12V", "VBD" + n, B)

# ---------------- three half bridges ----------------
for n in "123":
    B = "Half bridge " + n; k = int(n)
    fet = ("Transistor_FET:BSC040N08NS5", "HYG053N10NS1C2", "Package_TO_SOT_SMD:TDSON-8-1", "HYG053N10NS1C2", "C2986239", .214)
    P("Q%d" % (2*k-1), *fet, {1:"PH"+n,2:"PH"+n,3:"PH"+n,4:"GH"+n,5:"VBAT"}, B)
    P("Q%d" % (2*k), *fet, {1:"SRC"+n,2:"SRC"+n,3:"SRC"+n,4:"GL"+n,5:"PH"+n}, B)
    R("gh" + n, "10R", "HO" + n, "GH" + n, B); R("gl" + n, "10R", "LO" + n, "GL" + n, B)
    R("pdh" + n, "100k", "GH" + n, "PH" + n, B); R("pdl" + n, "100k", "GL" + n, "GND", B)
    P("RS" + n, "Device:R", "2mR 1% 3W", "Resistor_SMD:R_2512_6332Metric", "HoLLR2512-3W-2mR-1%", "C2994640", .04, {1:"SRC"+n,2:"GND"}, B)
    P("NT" + n, "Device:NetTie_2", "kelvin tie", "NetTie:NetTie-2_SMD_Pad0.5mm", "", "", 0, {1:"GND",2:"SNSP"+n}, B)
    for j in "abc": C("bus" + n + j, "2.2uF 100V", "VBAT", "GND", B)
    P("U%d" % (5+k), "Amplifier_Current:INA181", "INA181A1", "Package_TO_SOT_SMD:SOT-23-6", "INA181A1IDBVR", "C2058943", .30,
      {1:"AMP"+n,2:"GND",3:"SNSP"+n,4:"SRC"+n,5:"VREF",6:"3V3"}, B)
    C("amp" + n, "100nF", "3V3", "GND", B)
    R("cf" + n, "100R", "AMP" + n, "CURR" + n, B); C("cf" + n, "1nF", "CURR" + n, "GND", B)
    R("svh" + n, "39k", "PH" + n, "SENS" + n, B); R("svl" + n, "2.2k", "SENS" + n, "GND", B); C("sv" + n, "1nF", "SENS" + n, "GND", B)
    P("J%d" % k, "Mechanical:MountingHole_Pad", "PHASE " + n, "MountingHole:MountingHole_3.2mm_M3_Pad", "", "", 0, {1:"PH"+n}, B)

# ---------------- battery input and supplies ----------------
B = "Power input and supplies"
P("J4", "Mechanical:MountingHole_Pad", "BATT +", "MountingHole:MountingHole_3.2mm_M3_Pad", "", "", 0, {1:"VBAT"}, B)
P("J5", "Mechanical:MountingHole_Pad", "BATT -", "MountingHole:MountingHole_3.2mm_M3_Pad", "", "", 0, {1:"GND"}, B)
for i in "12":
    P("CB" + i, "Device:C_Polarized", "330uF 63V", "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm", "330uF 63V 105C, 10mm wide, 5mm pin spacing", "C437643", .25, {1:"VBAT",2:"GND"}, B)
P("D6", "Device:D_TVS", "SMBJ45A", "Diode_SMD:D_SMB", "SMBJ45A", "", .10, {1:"VBAT",2:"GND"}, B)
R("vinh", "39k", "VBAT", "VIN_SENS", B); R("vinl", "2.2k", "VIN_SENS", "GND", B); C("vin", "100nF", "VIN_SENS", "GND", B)
P("U3", "Regulator_Switching:LMR16006YQ", "LMR16006X", "Package_TO_SOT_SMD:TSOT-23-6", "LMR16006XDDCR", "C87080", .30,
  {1:"CB12",2:"GND",3:"FB12",5:"VBAT",6:"SW12"}, B)
C("in12", "2.2uF 100V", "VBAT", "GND", B); C("cb12", "100nF", "CB12", "SW12", B)
P("D7", "Device:D_Schottky", "SS110", "Diode_SMD:D_SMA", "SS110", "C360437", .04, {1:"SW12",2:"GND"}, B)
P("L1", "Device:L", "47uH", "Inductor_SMD:L_Sunlord_SWPA6045S", "SWPA6045S470MT", "", .15, {1:"SW12",2:"12V"}, B)
C("o12a", "22uF 25V", "12V", "GND", B); C("o12b", "22uF 25V", "12V", "GND", B)
R("fb12h", "150k", "12V", "FB12", B); R("fb12l", "10k", "FB12", "GND", B)
P("U4", "Regulator_Switching:TPS563200", "TPS563200", "Package_TO_SOT_SMD:TSOT-23-6", "TPS563200DDCR", "C97253", 1.03,
  {1:"GND",2:"SW5",3:"12V",4:"FB5",5:"12V",6:"CB5"}, B)
C("in5", "10uF 25V", "12V", "GND", B); C("cb5", "100nF", "CB5", "SW5", B)
P("L2", "Device:L", "4.7uH", "Inductor_SMD:L_Sunlord_SWPA4030S", "SWPA4030S4R7MT", "", .10, {1:"SW5",2:"5V"}, B)
C("o5a", "22uF 25V", "5V", "GND", B); C("o5b", "22uF 25V", "5V", "GND", B)
R("fb5h", "56k", "5V", "FB5", B); R("fb5l", "10k", "FB5", "GND", B)
P("D8", "Diode:BAT54C", "BAT54C", "Package_TO_SOT_SMD:SOT-23", "BAT54C", "", .02, {1:"VBUS",2:"5V",3:"LDO_IN"}, B)
P("U5", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5", "AP2112K-3.3TRG1", "C51118", .10,
  {1:"LDO_IN",2:"GND",3:"LDO_IN",5:"3V3"}, B)
C("ldoi", "10uF 25V", "LDO_IN", "GND", B); C("ldoo", "10uF 25V", "3V3", "GND", B)

# ---------------- sensors and connectors ----------------
B = "Connectors and sensing"
R("refh", "1k", "3V3", "VREF", B); R("refl", "1k", "VREF", "GND", B); C("ref", "1uF 50V", "VREF", "GND", B)
P("TH1", "Device:Thermistor_NTC", "10k NTC", R0, "10k NTC 0603 B3380", "C76589", .02, {1:"3V3",2:"TEMP_MOS"}, B)
R("tm", "10k", "TEMP_MOS", "GND", B); C("tm", "100nF", "TEMP_MOS", "GND", B)
P("J6", "Connector_Generic:Conn_01x06", "HALL / ENCODER", "Connector_JST:JST_PH_S6B-PH-SM4-TB_1x06-1MP_P2.00mm_Horizontal", "S6B-PH-SM4-TB", "", .15,
  {1:"5V",2:"TEMP_MOTOR",3:"HX1",4:"HX2",5:"HX3",6:"GND"}, B)
R("tmot", "10k", "3V3", "TEMP_MOTOR", B); C("tmot", "100nF", "TEMP_MOTOR", "GND", B)
for n in "123":
    R("hpu" + n, "2.2k", "3V3", "HX" + n, B); R("hs" + n, "100R", "HX" + n, "HALL" + n, B); C("h" + n, "1nF", "HALL" + n, "GND", B)
P("J7", "Connector_Generic:Conn_01x04", "UART to Teensy", "Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal", "S4B-PH-SM4-TB", "", .12,
  {1:"5V",2:"GND",3:"TX_OUT",4:"RX_IN"}, B)
R("txs", "100R", "UART_TX", "TX_OUT", B); R("rxs", "100R", "RX_IN", "UART_RX", B); R("rxpu", "10k", "3V3", "UART_RX", B)
P("J8", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", "TYPE-C-31-M-12", "C165948", .15,
  {"A1":"GND","A12":"GND","B1":"GND","B12":"GND","S1":"GND","A4":"VBUS","A9":"VBUS","B4":"VBUS","B9":"VBUS",
   "A5":"CC1","B5":"CC2","A6":"USBC_DP","B6":"USBC_DP","A7":"USBC_DM","B7":"USBC_DM"}, B)
R("cc1", "5.1k", "CC1", "GND", B); R("cc2", "5.1k", "CC2", "GND", B)
P("U9", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6", "C7519", .08,
  {1:"USBC_DP",6:"USB_DP",3:"USBC_DM",4:"USB_DM",2:"GND",5:"VBUS"}, B)
C("vbus", "1uF 50V", "VBUS", "GND", B)
P("J9", "Connector_Generic:Conn_01x04", "SWD", "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical", "", "", 0, {1:"3V3",2:"SWDIO",3:"SWCLK",4:"GND"}, B)
P("JP1", "Connector_Generic:Conn_01x02", "BOOT", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "", "", 0, {1:"3V3",2:"BOOT0"}, B)

DNP = {"J9", "JP1"}                    # bare holes, nothing fitted
HAND = {"CB1", "CB2"}                  # through-hole
NOT_PARTS = {"NT1","NT2","NT3","J1","J2","J3","J4","J5"}  # copper features, not components
