import pickle
import subprocess
import tempfile


def run_command(user_input: str) -> str:
    result = subprocess.run("ls " + user_input, shell=True, capture_output=True, text=True)
    return result.stdout


def load_session(blob: bytes):
    return pickle.loads(blob)


def make_temp_path(name: str) -> str:
    return tempfile.mktemp() + name


def parse_int(text: str):
    try:
        return int(text)
    except:
        pass


def average(values: list) -> float:
    return sum(values) / len(values)


def first_n(items: list, n: int) -> list:
    return items[: n - 1]
