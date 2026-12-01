# Based on the Modal docs example "Run a Jupyter notebook in a Modal Sandbox"
# https://modal.com/docs/examples/jupyter_sandbox
# Edited: GPU, longer timeout, volume, ML packages, HF cache on the volume.

import json
import secrets
import time
import urllib.request

import modal

app = modal.App.lookup("llm-project-jupyter", create_if_missing=True)

# Same volume you created with: modal volume create llm-project
volume = modal.Volume.from_name("llm-project", create_if_missing=True)

image = modal.Image.debian_slim(python_version="3.12").uv_pip_install(
    "jupyter~=1.1.0",
    "torch",
    "transformers",
    "accelerate",
    "huggingface_hub",
    "pandas",
)

token = secrets.token_urlsafe(13)
# Secrets become environment variables inside the sandbox.
# HF_HOME makes Hugging Face cache the model on the volume, not on the temporary disk.
env_secret = modal.Secret.from_dict(
    {"JUPYTER_TOKEN": token, "HF_HOME": "/data/hf_cache"}
)

JUPYTER_PORT = 8888

print("Creating sandbox")

with modal.enable_output():
    sandbox = modal.Sandbox.create(
        "jupyter",
        "notebook",
        "--no-browser",
        "--allow-root",
        "--ip=0.0.0.0",
        f"--port={JUPYTER_PORT}",
        "--NotebookApp.allow_origin='*'",
        "--NotebookApp.allow_remote_access=1",
        encrypted_ports=[JUPYTER_PORT],
        secrets=[env_secret],
        timeout=2 * 60 * 60,  # 2 hours, in seconds
        image=image,
        app=app,
        gpu="A10G",
        volumes={"/data": volume},
        workdir="/data",  # Jupyter opens here, so notebooks save to the volume
    )

print(f"Sandbox ID: {sandbox.object_id}")

tunnel = sandbox.tunnels()[JUPYTER_PORT]
url = f"{tunnel.url}/?token={token}"
print(f"Jupyter notebook is running at: {url}")


def is_jupyter_up():
    try:
        response = urllib.request.urlopen(f"{tunnel.url}/api/status?token={token}")
        if response.getcode() == 200:
            data = json.loads(response.read().decode())
            return data.get("started", False)
    except Exception:
        return False
    return False


timeout = 60  # seconds
start_time = time.time()
while time.time() - start_time < timeout:
    if is_jupyter_up():
        print("Jupyter is up and running!")
        break
    time.sleep(1)
else:
    print("Timed out waiting for Jupyter to start.")

print("When you are done, TERMINATE the sandbox at https://modal.com/sandboxes")