from ddgs import DDGS


# =====================================
# WEB SEARCH ENGINE
# =====================================

def search_web(query, max_results=5):

    """
    Search the internet and return useful results.
    """

    if not query or not query.strip():
        return []

    try:

        print("\n[WEB SEARCH] Searching the internet...")

        search_engine = DDGS()

        results = search_engine.text(
            query,
            region="in-en",
            safesearch="moderate",
            max_results=max_results
        )

        if not results:
            print("[WEB SEARCH] No results found.")
            return []

        formatted_results = []

        for result in results:

            formatted_results.append({

                "title": result.get("title", "No title"),

                "url": result.get("href", ""),

                "description": result.get("body", "No description")

            })

        print(
            f"[WEB SEARCH] "
            f"{len(formatted_results)} results found."
        )

        return formatted_results

    except Exception as error:

        print(f"[WEB SEARCH ERROR] {error}")

        return []


# =====================================
# FORMAT SEARCH RESULTS
# =====================================

def format_search_results(results):

    """
    Convert search results into readable text.
    """

    if not results:
        return "No information found on the internet."

    formatted_text = ""

    for index, result in enumerate(results, start=1):

        formatted_text += f"""
Result {index}

Title: {result['title']}

Description: {result['description']}

Source: {result['url']}

--------------------------------
"""

    return formatted_text


# =====================================
# TEST WEB SEARCH
# =====================================

if __name__ == "__main__":

    query = input("What do you want to search? ")

    results = search_web(query)

    print("\nSEARCH RESULTS:\n")

    print(format_search_results(results))