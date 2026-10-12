"""Where to learn a skill: searches for that exact skill on popular learning platforms."""

from urllib.parse import quote_plus


def learning_resources(skill: str) -> list[dict]:
    """Ordered list of {name, url, free} learning-platform links for `skill`."""
    name = skill.strip()
    query = quote_plus(name)
    return [
        {"name": "freeCodeCamp", "url": f"https://www.freecodecamp.org/news/search/?query={query}", "free": True},
        {"name": "YouTube", "url": f"https://www.youtube.com/results?search_query={quote_plus(name + ' full course for beginners')}", "free": True},
        {"name": "Coursera", "url": f"https://www.coursera.org/search?query={query}", "free": False},
        {"name": "Udemy", "url": f"https://www.udemy.com/courses/search/?q={query}", "free": False},
        {"name": "LinkedIn Learning", "url": f"https://www.linkedin.com/learning/search?keywords={query}", "free": False},
    ]
