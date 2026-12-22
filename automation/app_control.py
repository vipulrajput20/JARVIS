
import subprocess
import webbrowser


# =====================================
# APPLICATION CONTROL
# =====================================

APPLICATIONS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "paint": "mspaint.exe",
    "file explorer": "explorer.exe",
    "command prompt": "cmd.exe",
    "task manager": "taskmgr.exe",
    "control panel": "control.exe",
    "vscode": "code"
}


def open_application(app_name):
    """Open an allowed Windows application."""

    app_name = app_name.strip().lower()

    if app_name not in APPLICATIONS:
        return f"Sorry, I don't know how to open {app_name}."

    try:
        subprocess.Popen([APPLICATIONS[app_name]])

        return f"Successfully opened {app_name}."

    except FileNotFoundError:
        return (
            f"Sorry, {app_name} was not found "
            "on this computer."
        )

    except Exception as error:
        return f"Unable to open {app_name}: {error}"


# =====================================
# WEBSITE CONTROL
# =====================================

def open_website(url):
    """Open a website in the default browser."""

    url = url.strip()

    if not url:
        return "Please provide a website address."

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        webbrowser.open(url)

        return f"Opening website: {url}"

    except Exception as error:
        return f"Unable to open website: {error}"
