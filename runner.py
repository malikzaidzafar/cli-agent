import subprocess
import os

BLOCKED_COMMANDS = ["rm -rf", "mkfs", "dd if=/dev/zero"]

def run_command(cmd, timeout=5):
    if any(blocked in cmd for blocked in BLOCKED_COMMANDS):
        return {"error": "blocked command", "stdout": "", "stderr": ""}
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return {"stdout": result.stdout, "stderr": result.stderr, "returncode": result.returncode}
    except subprocess.TimeoutExpired:
        return {"error": "timeout expired", "stdout": "", "stderr": ""}

def read_file(path):
    try:
        with open(path, "r") as f:
            return {"stdout": f.read(), "stderr": "", "returncode": 0}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "returncode": 1}

def write_file(path, content):
    try:
        with open(path, "w") as f:
            f.write(content)
        return {"stdout": f"Successfully wrote to {path}", "stderr": "", "returncode": 0}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "returncode": 1}

def rename_file(src, dst):
    try:
        os.rename(src, dst)
        return {"stdout": f"Renamed {src} to {dst}", "stderr": "", "returncode": 0}
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "returncode": 1}

def search_text(pattern, path="."):
    return run_command(f"grep -r '{pattern}' {path}")