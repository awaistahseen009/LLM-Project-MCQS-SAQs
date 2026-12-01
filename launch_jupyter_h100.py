"""Launch a GPU-backed Jupyter notebook on Modal with persistent storage."""
import secrets
import time
import urllib.request

import modal

APP_NAME = "llm-project-jupyter"
VOLUME_NAME = "llm-project"
GPU = "H100"
TIMEOUT_HOURS = 2
JUPYTER_PORT = 8888


def main():
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    image = modal.Image.debian_slim(python_version="3.12").uv_pip_install(
        "jupyter~=1.1.0", "torch", "transformers>=4.51.0,<5",
        "accelerate", "huggingface_hub", "peft", "datasets",
        "safetensors", "pandas", "numpy", "scikit-learn",
        "matplotlib", "tensorboard", "tqdm", "sentencepiece",
    )
    token = secrets.token_urlsafe(32)
    env_secret = modal.Secret.from_dict({
        "JUPYTER_TOKEN": token,
        "HF_HOME": "/data/hf_cache",
        "HF_DATASETS_CACHE": "/data/hf_cache/datasets",
        "TOKENIZERS_PARALLELISM": "false",
    })
    print(f"Creating sandbox with {GPU}...")
    with modal.enable_output():
        sandbox = modal.Sandbox.create(
            "jupyter", "notebook", "--no-browser", "--allow-root",
            "--ip=0.0.0.0", f"--port={JUPYTER_PORT}",
            "--ServerApp.root_dir=/data", "--ServerApp.allow_remote_access=True",
            encrypted_ports=[JUPYTER_PORT], secrets=[env_secret],
            timeout=TIMEOUT_HOURS * 3600, image=image, app=app,
            gpu=GPU, cpu=4, memory=32768,
            volumes={"/data": volume}, workdir="/data",
        )
    print(f"Sandbox ID: {sandbox.object_id}")
    print("Terminate when finished: https://modal.com/sandboxes")
    tunnel = sandbox.tunnels()[JUPYTER_PORT]
    url = f"{tunnel.url}/?token={token}"
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            request = urllib.request.Request(
                f"{tunnel.url}/api/status",
                headers={"Authorization": f"token {token}"},
            )
            with urllib.request.urlopen(request, timeout=5) as response:
                if response.status == 200:
                    print("Jupyter is ready!")
                    break
        except Exception:
            pass
        time.sleep(2)
    else:
        print("Jupyter readiness check timed out; inspect sandbox logs.")
    print(f"Jupyter URL (keep private): {url}")
    print(f"GPU: {GPU} | Volume: {VOLUME_NAME} mounted at /data")
    print(f"Maximum sandbox lifetime: {TIMEOUT_HOURS} hours")
    print("Save checkpoints under /data/checkpoints and verify volume persistence before terminating.")


if __name__ == "__main__":
    main()
