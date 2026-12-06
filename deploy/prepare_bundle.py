"""Package one committed release and its setup files without Windows CRLF IDs."""
import argparse
from pathlib import Path
import subprocess
import tarfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-key", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path(".tmp/xr-learning-deploy"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    key = args.public_key.expanduser().read_text(encoding="utf-8").strip()
    if not key.startswith("ssh-ed25519 ") or "\n" in key:
        parser.error("Supply one OpenSSH Ed25519 PUBLIC key (.pub), never a private key.")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=root, text=True).strip():
        parser.error("Commit or set aside working changes first: the bundle contains committed code only.")
    output = args.output.resolve()
    if output.exists() and any(output.iterdir()):
        parser.error("Output folder is not empty; choose a new output path.")
    output.mkdir(parents=True, exist_ok=True)
    archive = output / "release.tar.gz"
    subprocess.run(["git", "archive", "--format=tar.gz", f"--output={archive}", sha], cwd=root, check=True)
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            if member.name.startswith("deploy/"):
                member.name = member.name[len("deploy/"):]
                if member.name:
                    bundle.extract(member, output, filter="data")
    (output / "release-id").write_bytes(f"{sha}-0-1\n".encode("ascii"))
    (output / "xr_learning_actions.pub").write_bytes((key + "\n").encode("utf-8"))
    print(f"Prepared {sha[:7]} in {output}. No private key or .env was included.")


if __name__ == "__main__":
    main()
