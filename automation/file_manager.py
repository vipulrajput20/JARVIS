
from pathlib import Path
import shutil


# =====================================
# JARVIS FILE WORKSPACE
# =====================================

WORKSPACE = Path.home() / "JARVIS_Workspace"
WORKSPACE.mkdir(parents=True, exist_ok=True)


def get_safe_path(path):
    """Keep file operations inside JARVIS workspace."""

    target = (WORKSPACE / path).resolve()

    try:
        target.relative_to(WORKSPACE.resolve())
    except ValueError:
        raise ValueError("Access outside JARVIS workspace is not allowed.")

    return target


# =====================================
# CREATE FILE
# =====================================

def create_file(file_path, content=""):

    try:
        path = get_safe_path(file_path)

        if path.exists():
            return "File already exists."

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

        return f"File created successfully: {path.name}"

    except Exception as error:
        return f"Unable to create file: {error}"


# =====================================
# CREATE FOLDER
# =====================================

def create_folder(folder_path):

    try:
        path = get_safe_path(folder_path)

        if path.exists():
            return "Folder already exists."

        path.mkdir(parents=True)

        return f"Folder created successfully: {path.name}"

    except Exception as error:
        return f"Unable to create folder: {error}"


# =====================================
# READ FILE
# =====================================

def read_file(file_path):

    try:
        path = get_safe_path(file_path)

        if not path.exists() or not path.is_file():
            return "File not found."

        if path.suffix.lower() not in [".txt", ".py", ".md", ".json", ".csv"]:
            return "Reading this file type is not supported yet."

        if path.stat().st_size > 1_000_000:
            return "File is too large to read (maximum 1 MB)."

        content = path.read_text(encoding="utf-8")

        return f"Content of {path.name}:\n\n{content}"

    except Exception as error:
        return f"Unable to read file: {error}"


# =====================================
# SEARCH FILE
# =====================================

def search_file(file_name):

    try:
        matches = []

        for path in WORKSPACE.rglob("*"):

            if path.is_file() and file_name.lower() in path.name.lower():
                matches.append(str(path.relative_to(WORKSPACE)))

        if not matches:
            return "No matching files found."

        return "Matching files:\n" + "\n".join(matches[:50])

    except Exception as error:
        return f"Unable to search files: {error}"


# =====================================
# COPY FILE
# =====================================

def copy_file(source, destination):

    try:
        source_path = get_safe_path(source)
        destination_path = get_safe_path(destination)

        if not source_path.is_file():
            return "Source file not found."

        if destination_path.exists():
            return "Destination already exists. Copy cancelled."

        destination_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(source_path, destination_path)

        return f"File copied successfully to {destination_path.name}"

    except Exception as error:
        return f"Unable to copy file: {error}"


# =====================================
# MOVE FILE
# =====================================

def move_file(source, destination):

    try:
        source_path = get_safe_path(source)
        destination_path = get_safe_path(destination)

        if not source_path.is_file():
            return "Source file not found."

        if destination_path.exists():
            return "Destination already exists. Move cancelled."

        destination_path.parent.mkdir(parents=True, exist_ok=True)

        shutil.move(str(source_path), str(destination_path))

        return f"File moved successfully to {destination_path.name}"

    except Exception as error:
        return f"Unable to move file: {error}"


# =====================================
# RENAME FILE
# =====================================

def rename_file(file_path, new_name):

    try:
        old_path = get_safe_path(file_path)

        if not old_path.is_file():
            return "File not found."

        new_path = old_path.with_name(new_name)

        new_path = get_safe_path(
            str(new_path.relative_to(WORKSPACE))
        )

        if new_path.exists():
            return "A file with this name already exists."

        old_path.rename(new_path)

        return f"File renamed successfully to {new_path.name}"

    except Exception as error:
        return f"Unable to rename file: {error}"


# =====================================
# DELETE FILE
# =====================================

def delete_file(file_path, confirmed=False):

    try:
        path = get_safe_path(file_path)

        if not path.is_file():
            return "File not found."

        if not confirmed:
            return (
                f"Confirmation required to delete {path.name}. "
                "Please confirm before deletion."
            )

        path.unlink()

        return f"File deleted successfully: {path.name}"

    except Exception as error:
        return f"Unable to delete file: {error}"


# =====================================
# LIST FILES
# =====================================

def list_files(folder_path="."):

    try:
        path = get_safe_path(folder_path)

        if not path.is_dir():
            return "Folder not found."

        items = []

        for item in path.iterdir():
            item_type = "Folder" if item.is_dir() else "File"
            items.append(f"{item_type}: {item.name}")

        if not items:
            return "This folder is empty."

        return "Workspace contents:\n" + "\n".join(items)

    except Exception as error:
        return f"Unable to list files: {error}"
