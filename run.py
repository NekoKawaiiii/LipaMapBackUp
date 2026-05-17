"""Development entry point.

In production prefer `gunicorn -w 4 'app:create_app()'`.
"""

import os

from app import create_app

# `create_app` is the Flask application factory defined in app/__init__.py
app = create_app()

if __name__ == "__main__":
    # Bind to 0.0.0.0 so the dev server is reachable from a phone on the same
    # network — useful when testing the responsive layout on mobile.
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=app.config.get("DEBUG", False),
    )
