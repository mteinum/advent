# ADV-2B variant A: komponenter og nett, rett fra koblingslisten i bruksnotat AN-01 (/diy, kapittel 3 og 4).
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
    "J1": ("Connector_Generic:Conn_01x02", "5V", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "Til USB-C-breakout, 5 V. Se errata E1."),
    "H1": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
    "H2": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
    "H3": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
    "H4": ("Mechanical:MountingHole_Pad", "M3", "MountingHole:MountingHole_3.2mm_M3_Pad_Via", "Festehull"),
}

# nett: [(ref, pinne)]
NETS = {
    "VCC": [("U1", "14"), ("U1", "4"), ("U1", "10"), ("U2", "14"), ("R1", "1"), ("R2", "1"),
            ("R3", "1"), ("R4", "1"), ("C3", "1"), ("C4", "1"), ("J1", "1"), ("D3", "1")],
    "GND": [("U1", "7"), ("U2", "7"), ("U2", "3"), ("U2", "5"), ("U2", "9"), ("U2", "11"), ("U2", "13"),
            ("C1", "2"), ("C2", "2"), ("C3", "2"), ("C4", "2"), ("SW1", "2"), ("SW2", "2"),
            ("T1", "1"), ("T2", "1"), ("J1", "2"), ("H1", "1"), ("H2", "1"), ("H3", "1"), ("H4", "1")],
    "CLK_KNAPP": [("U2", "1"), ("R1", "2"), ("C1", "1"), ("R5", "2")],
    "CLK_SW": [("SW1", "1"), ("R5", "1")],
    "CLK": [("U2", "2"), ("U1", "3")],
    "~{Q0}": [("U1", "6"), ("U1", "2"), ("U1", "11")],
    "~{Q1}": [("U1", "8"), ("U1", "12")],
    "RST": [("U1", "1"), ("U1", "13"), ("R2", "2"), ("C2", "1"), ("R6", "2"), ("D3", "2")],
    "RST_SW": [("SW2", "1"), ("R6", "1")],
    "Q0": [("U1", "5"), ("T2", "2")],
    "Q1": [("U1", "9"), ("T1", "2")],
    "D1_A": [("R3", "2"), ("D1", "2")],
    "D1_K": [("D1", "1"), ("T1", "3")],
    "D2_A": [("R4", "2"), ("D2", "2")],
    "D2_K": [("D2", "1"), ("T2", "3")],
}

# Ubrukte utganger på 74HC14 (inngangene ligger på GND over)
NO_CONNECT = [("U2", p) for p in ("4", "6", "8", "10", "12")]

POWER = {"VCC", "GND"}
