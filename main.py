from microbit import *
from Nezha_V2 import *
import neopixel
from enum import *
from tracking import *
from oled import *
from crash import *
import radio

# from distance import *
# from ASR import *

radio.on()
radio.config(group=42)

rgb = neopixel.NeoPixel(J2, 8)

kleuren = [
    (50, 0, 0),  # Rood
    (50, 20, 0),  # Oranje
    (50, 50, 0),  # Geel
    (0, 50, 0),  # Groen
    (0, 50, 50),  # Cyaan
    (0, 0, 50),  # Blauw
    (25, 0, 50),  # Paars
    (50, 0, 50),  # Magenta
    (50, 5, 20),  # Roze
]

actief = False
index = 0
laatste_wissel = 0


def fillRegenboog(kleur):
    for i in range(8):
        rgb[i] = kleur
    rgb.show()


def stopRegenboog():
    fillRegenboog((0, 0, 0))


def rainbow(index):
    fillRegenboog(kleuren[index])


display.show(Image.HEART)

robot = NEZHA_V2()

oled = OLED1306()
starttijd = 0
timerActief = False
laatste_seconden = -1
oled.set_clear()
oled.set_text(4, 2, "00:00")

lijn = TRACKING(J1)
LINKS_ZWART = 10
RECHTS_ZWART = 1

lastLine = None
lijnvolg_modus = False

crash_sensor = CRASH(J4)
crashWasDetected = False
boostActief = False
boostTot = 0


def rijden(links, rechts, boost):
    factor = 1.5 if boost else 1

    if links * factor < -80:
        L = 80
    else:
        L = links
    if rechts * factor > 80:
        R = 80
    else:
        R = rechts

    robot.nezha2MotorSpeedCtrolExport(motor.B, int(links * factor))
    robot.nezha2MotorSpeedCtrolExport(motor.C, int(rechts * factor))


while True:
    status = lijn.get_state()
    botsing = crash_sensor.crash_is_pressed()
    bericht = radio.receive()

    if botsing and not crashWasDetected:
        boostTot = running_time() + 2000

    crashWasDetected = botsing
    boostActief = running_time() < boostTot

    if bericht:
        if bericht == "A":
            lijnvolg_modus = True
            display.show("A")

        elif bericht == "B":
            lijnvolg_modus = False
            display.show("B")
            robot.nezha2MotorStop(motor.B)
            robot.nezha2MotorStop(motor.C)

        elif bericht == "C":
            # OLED timer starten
            timerActief = not timerActief
            if timerActief:
                starttijd = running_time()
                laatste_seconden = -1

        elif bericht == "D":
            # rainbow lights
            actief = not actief
            laatste_wissel = running_time() - 2000
            if not actief:
                stopRegenboog()

        elif not lijnvolg_modus and "," in bericht:

            waarden = bericht.split(",")
            x = int(waarden[0])
            y = int(waarden[1])

            sturen = ((x - 512) * 40) // 512
            gas = ((y - 512) * 40) // 512

            if abs(x - 512) < 100:
                sturen = 0
            if abs(y - 512) < 100:
                gas = 0

            links = gas - sturen
            rechts = gas + sturen

            rijden(-links, rechts, boostActief)

    if actief and running_time() - laatste_wissel >= 2000:
        rainbow(index)
        index = (index + 1) % len(kleuren)
        laatste_wissel = running_time()

    if timerActief:
        verstreken = (running_time() - starttijd) // 1000

        if verstreken != laatste_seconden:
            minuten = verstreken // 60
            seconden = verstreken % 60

            oled.set_text(4, 2, "%02d:%02d" % (minuten, seconden))
            laatste_seconden = verstreken

    if lijnvolg_modus:

        if status == 11:
            print("11")
            # Beide sensoren detecteren zwart: rechtdoor
            rijden(-30, 30, boostActief)

        elif status == LINKS_ZWART:
            print("10")
            # Lijn ligt links: naar links sturen
            lastLine = "left"
            rijden(-10, 40, boostActief)

        elif status == RECHTS_ZWART:
            print("01")
            # Lijn ligt rechts: naar rechts sturen
            lastLine = "right"
            rijden(-40, 10, boostActief)

        else:
            print("00")
            # Geen zwart gedetecteerd
            if lastLine == "left":
                rijden(0, 50, boostActief)

            elif lastLine == "right":
                rijden(-50, 0, boostActief)

            else:
                rijden(-30, 30, boostActief)

    sleep(20)
