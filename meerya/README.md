# Meerya

## SSH access (meerya.local)

SSH keys are set up — use passwordless SSH:

```bash
ssh meerya@meerya.local
# or, if you added the Host to ~/.ssh/config:
ssh meerya
```

**Convenience script** (same thing, from this directory):
```bash
./meerya-ssh.sh 'hostname'
./meerya-ssh.sh   # interactive shell
```

If keys aren’t available in some environment, set `MEERYA_SSH_PASSWORD` and the script will use sshpass instead.

## Echo cancellation

Simple acoustic echo cancellation (AEC) design and reference implementation:

- **Design:** [docs/echo-cancellation-design.md](docs/echo-cancellation-design.md) — NLMS-based AEC, integration with playback/capture, tuning.
- **Code:** `aec/simple_nlms_aec.py` — single-channel NLMS; run one instance per capture channel. Requires `numpy` (`pip install -r aec/requirements.txt`).
