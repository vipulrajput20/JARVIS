from core.smart_memory import (
    save_smart_memory,
    get_all_memories,
    search_memory,
    delete_memory
)


def normalize_key(key):
    key = key.strip().lower()

    if key.startswith("my "):
        key = key[3:]

    if key.startswith("that "):
        key = key[5:]

    return key.strip()


def detect_category(key):
    key = key.lower()

    if any(word in key for word in ["skill", "python", "javascript", "html", "css"]):
        return "skills"

    if any(word in key for word in ["career", "job", "internship"]):
        return "career"

    if any(word in key for word in ["goal", "dream", "target"]):
        return "goals"

    if any(word in key for word in ["project", "app", "website"]):
        return "projects"

    if any(word in key for word in ["study", "college", "education", "degree"]):
        return "education"

    if any(word in key for word in ["favorite", "prefer", "like"]):
        return "preferences"

    return "personal"


def handle_command(user_input):

    text = user_input.strip()
    lower_text = text.lower()

    # SHOW ALL MEMORIES
    if lower_text in [
        "show memories",
        "list memories",
        "my memories",
        "what do you remember"
    ]:

        memories = get_all_memories()

        if not memories:
            return "Abhi meri smart memory mein koi information saved nahi hai."

        response = "Ye information mujhe yaad hai:\n"

        for memory in memories:
            response += (
                f"\n- {memory['key']}: {memory['value']}"
            )

        return response

    # REMEMBER INFORMATION
    if lower_text.startswith("remember "):

        information = text[9:].strip()

        if information.lower().startswith("that "):
            information = information[5:].strip()

        if "=" in information:
            key, value = information.split("=", 1)

        elif " as " in information.lower():
            parts = information.split(" as ", 1)
            key, value = parts

        elif " is " in information.lower():
            parts = information.split(" is ", 1)
            key, value = parts

        else:
            return (
                "Information save karne ke liye aise bolo:\n"
                "Remember my name = Vipul"
            )

        key = normalize_key(key)
        value = value.strip()

        if not key or not value:
            return "Memory save nahi hui. Key aur value dono required hain."

        category = detect_category(key)

        saved = save_smart_memory(category, key, value)

        if saved:
            return f"Done! Mujhe yaad rahega ki {key} = {value}"

        return "Sorry, memory save nahi ho payi."

    # SEARCH MEMORY
    if lower_text.startswith("search memory "):

        query = text[len("search memory "):].strip()

        if not query:
            return "Kya search karna hai?"

        memories = search_memory(query)

        if not memories:
            return f"Mujhe '{query}' se related koi memory nahi mili."

        response = "Search results:\n"

        for memory in memories:
            response += f"\n- {memory['key']}: {memory['value']}"

        return response

    # FORGET MEMORY
    if lower_text.startswith("forget "):

        key = normalize_key(text[7:])

        if not key:
            return "Kis memory ko delete karna hai?"

        deleted = delete_memory(key)

        if deleted:
            return f"Memory '{key}' successfully delete kar di."

        return f"Mujhe '{key}' naam ki memory nahi mili."

    return None