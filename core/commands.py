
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

from core.brain import summarize_search_results


# =====================================
# COMMAND UTILITIES
# =====================================

def normalize_key(key):
    """Normalize memory keys."""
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
# REMEMBER COMMAND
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


# =====================================
# SHOW MEMORIES
# =====================================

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


# =====================================
# SEARCH MEMORY
# =====================================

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


# =====================================
# FORGET MEMORY
# =====================================

def forget_memory(key):

    key = normalize_key(key)

    if not key:
        return "Please specify which memory to forget."

    result = delete_memory(key)

    if result is False:
        return f"I couldn't find a memory named {key}."

    return f"I have forgotten the memory: {key}"


# =====================================
# AI POWERED WEB SEARCH
# =====================================

def web_search_command(query):

    query = query.strip()

    if not query:
        return "Please provide something to search on the internet."

    results = search_web(query, max_results=5)

    if not results:
        return "Sorry, I couldn't find any results. Please try again."

    print("\n[JARVIS AI] Analyzing search results...")

    answer = summarize_search_results(query, results)

    return answer


# =====================================
# MAIN COMMAND HANDLER
# =====================================

def handle_command(user_input):

    command = user_input.strip()

    if not command:
        return None

    lower_command = command.lower()

    # Show memories
    if lower_command in [
        "show memories",
        "list memories",
        "recall memories"
    ]:
        return show_memories()

    # Remember
    if lower_command.startswith("remember "):
        return remember_command(command)

    # Search memory
    if lower_command.startswith("search memory "):
        query = command[len("search memory "):]
        return search_memories(query)

    # Forget memory
    if lower_command.startswith("forget "):
        key = command[len("forget "):]
        return forget_memory(key)

    # Web search
    if lower_command.startswith("search web "):
        query = command[len("search web "):]
        return web_search_command(query)

    return None
