import argparse
from pathlib import Path
import shlex
import modal


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--gpu', default='none')
    parser.add_argument('--cpu', type=float, default=2)
    parser.add_argument('--memory', type=int, default=8192)
    parser.add_argument('--hours', type=float, default=2)
    parser.add_argument('--key', default=str(Path.home() / '.ssh' / 'id_ed25519.pub'))
    args = parser.parse_args()
    if min(args.cpu, args.memory, args.hours) <= 0:
        parser.error('Resources and timeout must be positive')
    key = Path(args.key).expanduser()
    if not key.is_file() or not key.read_text().startswith(('ssh-ed25519 ', 'ssh-rsa ', 'ecdsa-sha2-')):
        parser.error('Provide an existing SSH public key with --key')
    app = modal.App.lookup('llm-project-vscode', create_if_missing=True)
    volume = modal.Volume.from_name('llm-project', create_if_missing=False)
    image = (modal.Image.debian_slim(python_version='3.12')
        .apt_install('openssh-server', 'bash', 'curl', 'wget', 'git', 'tar', 'gzip', 'ca-certificates', 'libstdc++6')
        .uv_pip_install('jupyter~=1.1.0', 'ipykernel', 'torch', 'transformers>=4.51,<5', 'accelerate', 'huggingface_hub', 'peft', 'datasets>=3.2,<4', 'numpy==1.26.4', 'pyarrow==19.0.1', 'safetensors', 'pandas', 'scikit-learn', 'matplotlib', 'tensorboard', 'tqdm', 'sentencepiece')
        .run_commands('mkdir -p /run/sshd /root/.ssh && chmod 700 /root/.ssh')
        .add_local_file(str(key), '/root/.ssh/authorized_keys', copy=True))
    startup = "chmod 600 /root/.ssh/authorized_keys; ssh-keygen -A; exec /usr/sbin/sshd -D -e -o PermitRootLogin=prohibit-password -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no -o PubkeyAuthentication=yes -o AllowTcpForwarding=yes -o PermitUserEnvironment=yes"
    env = {'HF_HOME': '/data/hf_cache', 'HF_DATASETS_CACHE': '/data/hf_cache/datasets', 'TOKENIZERS_PARALLELISM': 'false'}
    startup = 'set -e; printf %s ' + shlex.quote(''.join(f'{k}={v}\n' for k,v in env.items())) + ' > /root/.ssh/environment; ' + startup
    with modal.enable_output():
        sb = modal.Sandbox.create('bash', '-c', startup, app=app, image=image,
            gpu=None if args.gpu.lower() == 'none' else args.gpu,
            cpu=args.cpu, memory=args.memory, timeout=int(args.hours*3600),
            volumes={'/data': volume}, workdir='/data', unencrypted_ports=[22],
            env=env)
    try:
        host, port = sb.tunnels()[22].tcp_socket
        print(f'Sandbox ID: {sb.object_id}')
        print(f'SSH endpoint: {host}:{port}')
        print('Verify the server fingerprint on first connection:')
        proc = sb.exec('bash', '-c', 'for f in /etc/ssh/ssh_host_*_key.pub; do ssh-keygen -lf "$f"; done')
        print(proc.stdout.read())
        proc.wait()
        identity = key.with_suffix('').as_posix()
        print('\nAdd this to your local SSH config (update on each launch):\n')
        print(f'Host modal-project\n    HostName {host}\n    Port {port}\n    User root\n    IdentityFile "{identity}"\n    IdentitiesOnly yes\n    StrictHostKeyChecking ask\n    ServerAliveInterval 30')
        print('\nConnect with VS Code Remote-SSH, then open /data.')
        print('Save files and verify modal volume ls llm-project before terminating.')
        print('Terminate at https://modal.com/sandboxes when finished.')
    except BaseException:
        sb.terminate()
        raise


if __name__ == '__main__':
    main()
