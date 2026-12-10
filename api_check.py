import os
import sys

from gradio_client import Client

space = os.environ.get("SPACE_NAME", "").strip()
token = os.environ.get("HF_TOKEN") or None

if not space:
    print("SPACE_NAME khali hai.")
    sys.exit(1)

print("Space:", space)

try:
    try:
        client = Client(space, token=token)
    except TypeError:
        client = Client(space, hf_token=token)
    client.view_api()
except Exception as error:
    print("API connect nahi hui:")
    print(error)
    sys.exit(1)
