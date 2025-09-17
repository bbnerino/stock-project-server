session = {
    "token": None,
}


def set_token(token: str):
    session["token"] = token


def get_token():
    return session["token"]


def clear_token():
    session["token"] = None
