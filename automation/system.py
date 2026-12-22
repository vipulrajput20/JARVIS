
import psutil
import platform
import shutil


def get_cpu_usage():
    """Get current CPU usage."""
    return psutil.cpu_percent(interval=1)


def get_ram_usage():
    """Get RAM usage information."""
    memory = psutil.virtual_memory()

    return {
        "total": round(memory.total / (1024 ** 3), 2),
        "available": round(memory.available / (1024 ** 3), 2),
        "used": round(memory.used / (1024 ** 3), 2),
        "percent": memory.percent
    }


def get_battery_status():
    """Get battery percentage and charging status."""
    battery = psutil.sensors_battery()

    if battery is None:
        return "Battery information is not available."

    status = "Charging" if battery.power_plugged else "Not charging"

    return {
        "percentage": battery.percent,
        "status": status
    }


def get_disk_usage():
    """Get disk storage information."""
    disk = shutil.disk_usage("C:\\")

    return {
        "total": round(disk.total / (1024 ** 3), 2),
        "used": round(disk.used / (1024 ** 3), 2),
        "free": round(disk.free / (1024 ** 3), 2),
        "percent": round((disk.used / disk.total) * 100, 2)
    }


def get_system_status():
    """Get complete computer system status."""
    ram = get_ram_usage()
    battery = get_battery_status()
    disk = get_disk_usage()

    return {
        "system": platform.system(),
        "processor": platform.processor(),
        "cpu_usage": get_cpu_usage(),
        "ram": ram,
        "battery": battery,
        "disk": disk
    }


def format_system_status():
    """Format system information into readable text."""
    data = get_system_status()

    battery = data["battery"]

    if isinstance(battery, dict):
        battery_text = (
            f'{battery["percentage"]}% ({battery["status"]})'
        )
    else:
        battery_text = battery

    return (
        "Here is your system status:\n\n"
        f'Operating System: {data["system"]}\n'
        f'CPU Usage: {data["cpu_usage"]}%\n'
        f'RAM Usage: {data["ram"]["percent"]}%\n'
        f'RAM Used: {data["ram"]["used"]} GB\n'
        f'RAM Available: {data["ram"]["available"]} GB\n'
        f'Battery: {battery_text}\n'
        f'Disk Usage: {data["disk"]["percent"]}%\n'
        f'Disk Free: {data["disk"]["free"]} GB'
    )
