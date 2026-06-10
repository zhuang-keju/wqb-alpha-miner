import os
import pickle
from pathlib import Path

import requests
from dotenv import load_dotenv


BRAIN_URL = "https://api.worldquantbrain.com"
SESSION_FILE = "wqb_session.pkl"
ENV_FILE = ".env"


def load_credentials(env_file=ENV_FILE):
    """
    Load WQB_EMAIL and WQB_PASSWORD from .env / environment variables.
    """
    load_dotenv(env_file)

    email = os.getenv("WQB_EMAIL")
    password = os.getenv("WQB_PASSWORD")

    if not email or not password:
        raise RuntimeError(
            "Missing WQB_EMAIL or WQB_PASSWORD. "
            "Create a .env file like:\n"
            "WQB_EMAIL=your_email@example.com\n"
            "WQB_PASSWORD=your_password_here"
        )

    return email, password


def login(session_file=SESSION_FILE, env_file=ENV_FILE):
    """
    Login to WorldQuant BRAIN API and save the authenticated session.
    """
    email, password = load_credentials(env_file)

    s = requests.Session()
    s.auth = (email, password)

    r = s.post(f"{BRAIN_URL}/authentication")
    print("login status:", r.status_code)

    if r.status_code not in (200, 201):
        print(r.text[:1000])
        r.raise_for_status()

    with open(session_file, "wb") as f:
        pickle.dump(s, f)

    print(f"saved session to {session_file}")
    return s


def load_session(path=SESSION_FILE):
    """
    Load saved session. If missing, login automatically.
    """
    if not Path(path).exists():
        print(f"{path} not found, logging in...")
        return login(session_file=path)

    with open(path, "rb") as f:
        return pickle.load(f)


if __name__ == "__main__":
    login()