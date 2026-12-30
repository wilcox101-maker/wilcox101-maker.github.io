"""The signatures of the store list and of firmware images (docs/lafvin/signing.md): checking only, no private key in here. MIT licence.

The same file is in wilcox101-maker.github.io/tools; change both together. Needs OpenSSL, on Windows the one in Git for Windows.
"""
import base64
import binascii
import os
import shutil
import subprocess
import tempfile

NAMES = ("main", "spare")
# In front of what is signed, so that a signature for one kind of thing can't be passed off as one for another
CONTEXT = b"lafvin-retro-game app list 1\n"
IMAGE_CONTEXT = b"lafvin-retro-game firmware 1\n"
SIG_MAX = 128


class Trouble(Exception):
    pass


def openssl():
    found = shutil.which("openssl")
    for folder in (os.environ.get("ProgramFiles", ""), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        for part in ("usr/bin", "ucrt64/bin", "mingw64/bin"):
            path = os.path.join(folder, "Git", part, "openssl.exe")
            if not found and folder and os.path.isfile(path):
                found = path
    if not found:
        raise Trouble("OpenSSL was not found. On Windows, install Git for Windows; it comes with it.")
    return found


def run(*args, data=None, ask=False):
    """ask: OpenSSL itself asks for the passphrase; this script never sees it"""
    done = subprocess.run([openssl(), *args], input=data, stdout=subprocess.PIPE, stderr=None if ask else subprocess.PIPE)
    if done.returncode:
        raise Trouble("OpenSSL said no%s" % ("." if ask else ": " + done.stderr.decode("utf-8", "replace").strip()[-300:]))
    return done.stdout


def public_der(pem_path):
    """The key as the kit has it. Refuses anything but P-256, the one curve the kit is asked to know."""
    der = run("pkey", "-pubin", "-in", pem_path, "-outform", "DER")
    if len(der) != 91 or der[:27] != bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d03010703420004"):
        raise Trouble("%s is not a P-256 public key" % pem_path)
    return der


def der_ok(context, data, signature, pem_paths):
    """True if one of the public keys made this signature (DER) for exactly these bytes"""
    with tempfile.TemporaryDirectory() as folder:
        sig, message = os.path.join(folder, "sig"), os.path.join(folder, "message")
        for path, parts in ((sig, [signature]), (message, [context, data])):
            with open(path, "wb") as f:
                f.writelines(parts)
        for pem in pem_paths:
            public_der(pem)
            done = subprocess.run([openssl(), "dgst", "-sha256", "-verify", pem, "-signature", sig, message],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if done.returncode == 0:
                return True
    return False


def signature_ok(raw, sig_text, pem_paths):
    """The same for a list and the text in its .sig file"""
    try:
        if len(sig_text) > SIG_MAX:
            return False
        signature = base64.b64decode(sig_text.strip(), validate=True)
    except (ValueError, binascii.Error):
        return False
    return der_ok(CONTEXT, raw, signature, pem_paths)


def key_files(folder):
    paths = [os.path.join(folder, name + ".pem") for name in NAMES]
    missing = [p for p in paths if not os.path.isfile(p)]
    if missing:
        raise Trouble("no public key at %s" % ", ".join(missing))
    return paths
