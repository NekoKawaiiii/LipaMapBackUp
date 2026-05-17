# LipaMap — Flask Auth with Google reCAPTCHA v2

Secure login & registration for LipaMap using Flask, PostgreSQL (Neon), and
Google reCAPTCHA v2 Checkbox. Includes server-side token verification, CSRF
protection, password hashing, rate limiting against brute-force attacks, and
a responsive UI that works on desktop and mobile.

## Why reCAPTCHA v2 Checkbox (and not v3)?

- v2 Checkbox gives users a clear, explicit interaction ("I'm not a robot"),
  which is easier to communicate in error messages like *"Please verify that
  you are not a robot."*
- v3 returns only a score and requires per-action tuning, which is harder to
  reason about for a login/register flow.
- Both are still supported by Google; v2 Checkbox is the most compatible
  choice for traditional server-rendered HTML forms.

## Project layout

```
LipaMapBackUp/
├── app/
│   ├── __init__.py        # Flask app factory + extensions
│   ├── config.py          # Loads env vars (site key, secret key, DB URL)
│   ├── extensions.py      # db, login_manager, csrf, limiter singletons
│   ├── models.py          # User model
│   ├── recaptcha.py       # Server-side reCAPTCHA verification helper
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── forms.py       # WTForms for login & register
│   │   └── routes.py      # /login, /register, /logout, /dashboard
│   ├── templates/         # Jinja2 templates
│   └── static/css/        # Responsive stylesheet
├── run.py                 # Entry point: `python run.py`
├── requirements.txt
├── .env.example
└── .gitignore
```

## Setup

1. **Create reCAPTCHA keys** at <https://www.google.com/recaptcha/admin>
   (choose **reCAPTCHA v2 → "I'm not a robot" Checkbox**), then add your
   domains (`localhost` is allowed for dev).

2. **Configure environment**:

   ```bash
   cp .env.example .env
   # then edit .env and fill in SECRET_KEY, DATABASE_URL,
   # RECAPTCHA_SITE_KEY, RECAPTCHA_SECRET_KEY
   ```

3. **Install & run**:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   python run.py
   ```

   The first run automatically creates the `users` table in your Neon
   database via SQLAlchemy.

## Security features at a glance

| Concern                       | Mitigation                                       |
| ----------------------------- | ------------------------------------------------ |
| Bot signups / form spam       | Google reCAPTCHA v2 (client widget + server verify) |
| Brute-force login             | Flask-Limiter: 5 login attempts / minute / IP    |
| CSRF                          | Flask-WTF CSRF tokens on every form              |
| Password storage              | `werkzeug.security` PBKDF2-SHA256 hashes         |
| Session hijacking             | HTTP-only, SameSite=Lax session cookies          |
| reCAPTCHA outage              | Configurable fail-open/closed; default fail-closed |
| Secret leakage                | Keys loaded from env vars, never hard-coded      |

## How reCAPTCHA validation works here

1. The browser loads the Google widget with the **site key** only.
2. On submit, Google injects a `g-recaptcha-response` token into the form.
3. The Flask view sends `{secret, response, remoteip}` to
   `https://www.google.com/recaptcha/api/siteverify` with a 5-second timeout.
4. If Google returns `success: false` or the request times out, the form is
   rejected and the user sees *"Please verify that you are not a robot."*
5. Only after a successful verification does the view call the actual
   register/login logic.
