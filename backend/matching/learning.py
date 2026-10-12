"""Where to learn a missing skill: official docs for common skills, plus searches on learning platforms.

Platform links are searches for the exact skill, so they stay current and work for any skill.
"""

from urllib.parse import quote_plus

# Official / canonical free learning material for common skills (keys are lower-case).
OFFICIAL = {
    "python": "https://docs.python.org/3/tutorial/",
    "javascript": "https://developer.mozilla.org/en-US/docs/Learn/JavaScript",
    "typescript": "https://www.typescriptlang.org/docs/handbook/intro.html",
    "react": "https://react.dev/learn",
    "react.js": "https://react.dev/learn",
    "next.js": "https://nextjs.org/learn",
    "vue": "https://vuejs.org/tutorial/",
    "angular": "https://angular.dev/tutorials",
    "node.js": "https://nodejs.org/en/learn/getting-started/introduction-to-nodejs",
    "html": "https://developer.mozilla.org/en-US/docs/Learn/HTML",
    "css": "https://developer.mozilla.org/en-US/docs/Learn/CSS",
    "tailwind": "https://tailwindcss.com/docs/installation",
    "django": "https://docs.djangoproject.com/en/stable/intro/tutorial01/",
    "flask": "https://flask.palletsprojects.com/en/stable/tutorial/",
    "fastapi": "https://fastapi.tiangolo.com/tutorial/",
    "java": "https://dev.java/learn/",
    "go": "https://go.dev/tour/",
    "golang": "https://go.dev/tour/",
    "rust": "https://doc.rust-lang.org/book/",
    "sql": "https://www.w3schools.com/sql/",
    "postgresql": "https://www.postgresql.org/docs/current/tutorial.html",
    "mysql": "https://dev.mysql.com/doc/refman/8.0/en/tutorial.html",
    "mongodb": "https://learn.mongodb.com/",
    "graphql": "https://graphql.org/learn/",
    "git": "https://git-scm.com/book/en/v2",
    "linux": "https://linuxjourney.com/",
    "docker": "https://docs.docker.com/get-started/",
    "kubernetes": "https://kubernetes.io/docs/tutorials/kubernetes-basics/",
    "aws": "https://skillbuilder.aws/",
    "azure": "https://learn.microsoft.com/en-us/training/azure/",
    "gcp": "https://cloud.google.com/learn/training",
    "pandas": "https://pandas.pydata.org/docs/getting_started/intro_tutorials/",
    "numpy": "https://numpy.org/learn/",
    "machine learning": "https://developers.google.com/machine-learning/crash-course",
    "pytorch": "https://pytorch.org/tutorials/",
    "tensorflow": "https://www.tensorflow.org/tutorials",
    "spark": "https://spark.apache.org/docs/latest/quick-start.html",
    "pyspark": "https://spark.apache.org/docs/latest/api/python/getting_started/index.html",
    "kafka": "https://kafka.apache.org/quickstart",
    "airflow": "https://airflow.apache.org/docs/apache-airflow/stable/tutorial/index.html",
    "power bi": "https://learn.microsoft.com/en-us/training/powerplatform/power-bi",
    "tableau": "https://www.tableau.com/learn/training",
    "excel": "https://support.microsoft.com/en-us/excel",
    "salesforce": "https://trailhead.salesforce.com/",
    "figma": "https://help.figma.com/hc/en-us",
}


def learning_resources(skill: str) -> list[dict]:
    """Ordered list of {name, url, free} to learn `skill`: official docs first, then platforms."""
    name = skill.strip()
    query = quote_plus(name)
    resources = []
    official = OFFICIAL.get(name.lower())
    if official:
        resources.append({"name": "Official guide", "url": official, "free": True})
    resources += [
        {"name": "freeCodeCamp", "url": f"https://www.freecodecamp.org/news/search/?query={query}", "free": True},
        {"name": "YouTube", "url": f"https://www.youtube.com/results?search_query={quote_plus(name + ' full course for beginners')}", "free": True},
        {"name": "Coursera", "url": f"https://www.coursera.org/search?query={query}", "free": False},
        {"name": "Udemy", "url": f"https://www.udemy.com/courses/search/?q={query}", "free": False},
        {"name": "LinkedIn Learning", "url": f"https://www.linkedin.com/learning/search?keywords={query}", "free": False},
    ]
    return resources
