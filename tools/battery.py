import psutil

def run(command, talk):

    if "battery" in command:

        try:
            battery = psutil.sensors_battery()
        except Exception:
            battery = None
        if battery is None:
            talk("Battery status is unavailable on this device.")
            return True

        percent = battery.percent
        talk(f"Battery is {percent} percent")

        return True

    return False