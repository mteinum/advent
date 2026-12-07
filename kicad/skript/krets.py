# ADV-2B: komponenter og nett, rett fra koblingslistene i bruksnotat AN-01 (/diy, kapittel 3, 4 og 6).
# XIAO-modulen i J2 og J3 er kortets strøminngang (USB-C, 5 V), og med koden i fastvare/ trykker den på knappene.
# NISSE_DETECT (J4, D4, R13) lyser bare 24. desember, når modulen ser bevegelse.
# Leses av lag_skjema.py og lag_kort.py, så skjema og kort alltid har samme nettliste.

# ref: (bibliotekssymbol, verdi, fotavtrykk, beskrivelse)
PARTS = {
    "U1": ("74xx:74HC74", "74HC74", "Package_DIP:DIP-14_W7.62mm", "Dobbel D-vippe. Selve registeret."),
    "U2": ("74xx:74HC14", "74HC14", "Package_DIP:DIP-14_W7.62mm", "Seks Schmitt-invertere. Vi bruker én."),
    "T1": ("Transistor_FET:2N7000", "2N7000", "Package_TO_SOT_THT:TO-92_Inline_Wide", "N-MOSFET for D1 (Q1)"),
    "T2": ("Transistor_FET:2N7000", "2N7000", "Package_TO_SOT_THT:TO-92_Inline_Wide", "N-MOSFET for D2 (Q0)"),
    "D1": ("Device:LED", "Flicker-LED", "LED_THT:LED_D5.0mm", "5 mm varmhvit med blafre-IC, venstre lys, Q1"),
    "D2": ("Device:LED", "Flicker-LED", "LED_THT:LED_D5.0mm", "5 mm varmhvit med blafre-IC, høyre lys, Q0"),
    "R1": ("Device:R", "47k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Pull-up, søndagsknappen"),
    "R2": ("Device:R", "47k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Pull-up, resetknappen"),
    "R3": ("Device:R", "100", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Ca. 20 mA i D1 ved 5 V"),
    "R4": ("Device:R", "100", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Ca. 20 mA i D2 ved 5 V"),
    "R5": ("Device:R", "220", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Skåner kontaktene i søndagsknappen når C1 lades ut"),
    "R6": ("Device:R", "220", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Skåner kontaktene i resetknappen når C2 lades ut"),
    "D3": ("Device:D", "1N4148", "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal", "Tømmer C2 når strømmen går, så reset virker etter korte brudd"),
    "C1": ("Device:C", "1u", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "Keramisk. Filter for søndagsknappen (τ ≈ 47 ms)"),
    "C2": ("Device:C", "1u", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "Keramisk. Power-on reset"),
    "C3": ("Device:C", "100n", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "Avkobling U1"),
    "C4": ("Device:C", "100n", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "Avkobling U2"),
    "SW1": ("Switch:SW_Push", "søndag", "Button_Switch_THT:SW_PUSH_6mm", "Taktil bryter, CLK"),
    "SW2": ("Switch:SW_Push", "25. des", "Button_Switch_THT:SW_PUSH_6mm", "Taktil bryter, RST"),
    # ---- XIAO ESP32-C3 i to hylselister: strøm til alt, og den som trykker på knappene.
    "J2": ("Connector_Generic:Conn_01x07", "XIAO D0–D6", "Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical", "XIAO ESP32-C3, raden med D0–D6"),
    "J3": ("Connector_Generic:Conn_01x07", "XIAO 5V–D7", "Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical", "XIAO ESP32-C3, raden med 5V, GND, 3V3 og D10–D7"),
    "T3": ("Transistor_FET:2N7000", "2N7000", "Package_TO_SOT_THT:TO-92_Inline_Wide", "Trykker på søndagsknappen for modulen"),
    "T4": ("Transistor_FET:2N7000", "2N7000", "Package_TO_SOT_THT:TO-92_Inline_Wide", "Trykker på resetknappen for modulen"),
    "R7": ("Device:R", "47k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Holder T3 av til modulen har startet"),
    "R8": ("Device:R", "47k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Holder T4 av til modulen har startet"),
    "R9": ("Device:R", "22k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Spenningsdeler, Q0 fra 5 V til 3,3 V"),
    "R10": ("Device:R", "47k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Spenningsdeler, Q0 fra 5 V til 3,3 V"),
    "R11": ("Device:R", "22k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Spenningsdeler, Q1 fra 5 V til 3,3 V"),
    "R12": ("Device:R", "47k", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Spenningsdeler, Q1 fra 5 V til 3,3 V"),
    # ---- NISSE_DETECT
    "J4": ("Connector_Generic:Conn_01x03", "AM312", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "PIR-sensor AM312: +, UT, −"),
    "D4": ("Device:LED", "Rød 3 mm", "LED_THT:LED_D3.0mm", "NISSE_DETECT"),
    "R13": ("Device:R", "220", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Ca. 6 mA i D4 ved 3,3 V"),
    # ---- piezo: lyd ved ny søndag og når nissen oppdages
    "BZ1": ("Device:Buzzer", "Piezo", "Buzzer_Beeper:Buzzer_15x7.5RM7.6", "Passiv piezo, 14 mm, 7,6 mm mellom beina"),
    "R14": ("Device:R", "220", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "Begrenser strømmen fra modulen til piezoen"),
    "H1": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
    "H2": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
    "H3": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
    "H4": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
}

# nett: [(ref, pinne)]
NETS = {
    "VCC": [("U1", "14"), ("U1", "4"), ("U1", "10"), ("U2", "14"), ("R1", "1"), ("R2", "1"),
            ("R3", "1"), ("R4", "1"), ("C3", "1"), ("C4", "1"), ("D3", "1"), ("J3", "1")],
    "GND": [("U1", "7"), ("U2", "7"), ("U2", "3"), ("U2", "5"), ("U2", "9"), ("U2", "11"), ("U2", "13"),
            ("C1", "2"), ("C2", "2"), ("C3", "2"), ("C4", "2"), ("SW1", "2"), ("SW2", "2"),
            ("T1", "1"), ("T2", "1"), ("H1", "1"), ("H2", "1"), ("H3", "1"), ("H4", "1"),
            ("J3", "2"), ("T3", "1"), ("T4", "1"), ("R7", "2"), ("R8", "2"), ("R10", "2"), ("R12", "2"), ("J4", "3"), ("D4", "1"), ("BZ1", "2")],
    "CLK_KNAPP": [("U2", "1"), ("R1", "2"), ("C1", "1"), ("R5", "2")],
    "CLK_SW": [("SW1", "1"), ("R5", "1"), ("T3", "3")],
    "CLK": [("U2", "2"), ("U1", "3")],
    "~{Q0}": [("U1", "6"), ("U1", "2"), ("U1", "11")],
    "~{Q1}": [("U1", "8"), ("U1", "12")],
    "RST": [("U1", "1"), ("U1", "13"), ("R2", "2"), ("C2", "1"), ("R6", "2"), ("D3", "2")],
    "RST_SW": [("SW2", "1"), ("R6", "1"), ("T4", "3")],
    "Q0": [("U1", "5"), ("T2", "2"), ("R9", "1")],
    "Q1": [("U1", "9"), ("T1", "2"), ("R11", "1")],
    "D1_A": [("R3", "2"), ("D1", "2")],
    "D1_K": [("D1", "1"), ("T1", "3")],
    "D2_A": [("R4", "2"), ("D2", "2")],
    "D2_K": [("D2", "1"), ("T2", "3")],
    # XIAO sett ovenfra med USB opp: J2 er venstre rad (D0 øverst), J3 er høyre rad (5V øverst).
    "CLK_UT": [("J2", "2"), ("T3", "2"), ("R7", "1")],       # D1 / GPIO3
    "RST_UT": [("J2", "3"), ("T4", "2"), ("R8", "1")],       # D2 / GPIO4
    "Q0_3V3": [("J2", "4"), ("R9", "2"), ("R10", "1")],      # D3 / GPIO5
    "Q1_3V3": [("J2", "5"), ("R11", "2"), ("R12", "1")],     # D4 / GPIO6
    "NISSE_LED": [("J2", "6"), ("R13", "1")],                # D5 / GPIO7
    "NISSE_A": [("R13", "2"), ("D4", "2")],
    "SUMMER": [("J3", "7"), ("R14", "1")],                    # D7 / GPIO20
    "SUMMER_A": [("R14", "2"), ("BZ1", "1")],
    "3V3": [("J3", "3"), ("J4", "1")],
    "PIR": [("J3", "4"), ("J4", "2")],                       # D10 / GPIO10
}

# Ubrukte utganger på 74HC14 (inngangene ligger på GND over)
NO_CONNECT = [("U2", p) for p in ("4", "6", "8", "10", "12")]
# Ledige pinner på XIAO. D0, D8 og D9 styrer oppstarten av ESP32-C3 og får stå i fred.
NO_CONNECT += [("J2", "1"), ("J2", "7"), ("J3", "5"), ("J3", "6")]

POWER = {"VCC", "GND"}
