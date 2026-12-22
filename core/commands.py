
from core.smart_memory import (
    save_smart_memory,
    get_all_memories,
    search_memory,
    delete_memory
)

from automation.web_search import (
    search_web,
    format_search_results
)

from automation.system import (
    get_cpu_usage,
    get_ram_usage,
    get_battery_status,
    get_disk_usage,
    format_system_status
)

from automation.app_control import (
    open_application,
    open_website
)

from automation.file_manager import (
    create_file,
    create_folder,
    read_file,
    search_file,
    copy_file,
    move_file,
    rename_file,
    delete_file,
    list_files
)

from core.brain import summarize_search_results


# =====================================
# COMMAND UTILITIES
# =====================================

def normalize_key(key):
    return key.strip().lower().replace(" ", "_")


def detect_category(key):

    key = key.lower()

    if any(word in key for word in ["name", "age", "city"]):
        return "personal"

    if any(word in key for word in ["college", "degree", "study"]):
        return "education"

    if any(word in key for word in ["job", "career", "work"]):
        return "career"

    if any(word in key for word in ["python", "javascript", "skill"]):
        return "skills"

    if any(word in key for word in ["goal", "target", "dream"]):
        return "goals"

    if any(word in key for word in ["project", "app", "website"]):
        return "projects"

    return "personal"


# =====================================
# SMART MEMORY
# =====================================

def remember_command(user_input):

    content = user_input[8:].strip()

    if "=" not in content:
        return "Please use: Remember key = value"

    key, value = content.split("=", 1)

    key = normalize_key(key)
    value = value.strip()

    if not key or not value:
        return "Please provide both memory key and value."

    category = detect_category(key)
    save_smart_memory(category, key, value)

    return f"Successfully remembered: {key} = {value}"


def show_memories():

    memories = get_all_memories()

    if not memories:
        return "I don't have any saved memories yet."

    response = "Here are your saved memories:\n"

    for index, memory in enumerate(memories, start=1):
        response += (
            f"\n{index}. "
            f"{memory['key']}: {memory['value']}"
        )

    return response


def search_memories(query):

    query = query.strip()

    if not query:
        return "Please provide something to search."

    results = search_memory(query)

    if not results:
        return f"I couldn't find any memory related to {query}."

    response = f"Memories matching '{query}':\n"

    for memory in results:
        response += (
            f"\n- {memory['key']}: "
            f"{memory['value']}"
        )

    return response


def forget_memory(key):

    key = normalize_key(key)

    if not key:
        return "Please specify which memory to forget."

    result = delete_memory(key)

    if result is False:
        return f"I couldn't find a memory named {key}."

    return f"I have forgotten the memory: {key}"


# =====================================
# WEB SEARCH
# =====================================

def web_search_command(query):

    query = query.strip()

    if not query:
        return "Please provide something to search on the internet."

    results = search_web(query, max_results=5)

    if not results:
        return "Sorry, I couldn't find any results. Please try again."

    print("\n[JARVIS AI] Analyzing search results...")

    return summarize_search_results(query, results)


# =====================================
# SYSTEM MONITORING
# =====================================

def system_status_command():
    return format_system_status()


def cpu_status_command():
    return f"Your current CPU usage is {get_cpu_usage()}%."


def ram_status_command():

    ram = get_ram_usage()

    return (
        f"RAM Usage: {ram['percent']}%\n"
        f"RAM Used: {ram['used']} GB\n"
        f"RAM Available: {ram['available']} GB\n"
        f"Total RAM: {ram['total']} GB"
    )


def battery_status_command():

    battery = get_battery_status()

    if isinstance(battery, dict):
        return (
            f"Battery: {battery['percentage']}%\n"
            f"Status: {battery['status']}"
        )

    return battery


def disk_status_command():

    disk = get_disk_usage()

    return (
        f"Disk Usage: {disk['percent']}%\n"
        f"Used Storage: {disk['used']} GB\n"
        f"Free Storage: {disk['free']} GB\n"
        f"Total Storage: {disk['total']} GB"
    )


# =====================================
# APPLICATION CONTROL
# =====================================

def application_command(app_name):

    if not app_name.strip():
        return "Please specify an application to open."

    return open_application(app_name)


def website_command(url):

    if not url.strip():
        return "Please provide a website address."

    return open_website(url)


# =====================================
# FILE MANAGEMENT
# =====================================

def file_manager_command(command):

    lower = command.lower()

    # Create file
    if lower.startswith("create file "):

        path = command[len("create file "):].strip()

        if not path:
            return "Please provide a file name."

        return create_file(path)

    # Create folder
    if lower.startswith("create folder "):

        path = command[len("create folder "):].strip()

        if not path:
            return "Please provide a folder name."

        return create_folder(path)

    # Read file
    if lower.startswith("read file "):

        path = command[len("read file "):].strip()

        if not path:
            return "Please provide a file name."

        return read_file(path)

    # Search file
    if lower.startswith("search file "):

        name = command[len("search file "):].strip()

        if not name:
            return "Please provide a file name to search."

        return search_file(name)

    # Copy file: copy file source | destination
    if lower.startswith("copy file "):

        parts = command[len("copy file "):].split("|", 1)

        if len(parts) != 2:
            return "Use: copy file source | destination"

        return copy_file(parts[0].strip(), parts[1].strip())

    # Move file: move file source | destination
    if lower.startswith("move file "):

        parts = command[len("move file "):].split("|", 1)

        if len(parts) != 2:
            return "Use: move file source | destination"

        return move_file(parts[0].strip(), parts[1].strip())

    # Rename file: rename file old name | new name
    if lower.startswith("rename file "):

        parts = command[len("rename file "):].split("|", 1)

        if len(parts) != 2:
            return "Use: rename file old_name | new_name"

        return rename_file(parts[0].strip(), parts[1].strip())

    # Delete file requires explicit confirmation
    if lower.startswith("delete file "):

        content = command[len("delete file "):].strip()

        if content.lower().endswith(" confirm"):
            path = content[:-8].strip()
            return delete_file(path, confirmed=True)

        return (
            "Deletion requires confirmation.\n"
            "Use: delete file filename.txt confirm"
        )

    # List files
    if lower in ["list files", "show files", "list workspace"]:
        return list_files()

    return None


# =====================================
# MAIN COMMAND HANDLER
# =====================================

def handle_command(user_input):

    command = user_input.strip()

    if not command:
        return None

    lower_command = command.lower()

    # Smart Memory
    if lower_command in [
        "show memories",
        "list memories",
        "recall memories"
    ]:
        return show_memories()

    if lower_command.startswith("remember "):
        return remember_command(command)

    if lower_command.startswith("search memory "):
        query = command[len("search memory "):]
        return search_memories(query)

    if lower_command.startswith("forget "):
        key = command[len("forget "):]
        return forget_memory(key)

    # Web Search
    if lower_command.startswith("search web "):
        query = command[len("search web "):]
        return web_search_command(query)

    # System Monitoring
    if lower_command in [
        "system status",
        "check system",
        "system report",
        "computer status"
    ]:
        return system_status_command()

    if lower_command in [
        "cpu usage",
        "check cpu",
        "cpu status"
    ]:
        return cpu_status_command()

    if lower_command in [
        "ram usage",
        "check ram",
        "ram status",
        "memory usage"
    ]:
        return ram_status_command()

    if lower_command in [
        "battery status",
        "check battery",
        "battery level"
    ]:
        return battery_status_command()

    if lower_command in [
        "disk usage",
        "check disk",
        "disk status",
        "storage status"
    ]:
        return disk_status_command()

    # Application Control
    if lower_command.startswith("open website "):
        url = command[len("open website "):]
        return website_command(url)

    if lower_command.startswith("open app "):
        app_name = command[len("open app "):]
        return application_command(app_name)

    if lower_command.startswith("open "):
        app_name = command[len("open "):]
        return application_command(app_name)

    # File Management
    if lower_command.startswith((
        "create file ",
        "create folder ",
        "read file ",
        "search file ",
        "copy file ",
        "move file ",
        "rename file ",
        "delete file "
    )):
        return file_manager_command(command)

    if lower_command in [
        "list files",
        "show files",
        "list workspace"
    ]:
        return list_files()

    return None
