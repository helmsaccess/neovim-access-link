"""Drive the isolated Hyper-V console and mirror its PowerShell Direct test ledger."""
import base64
import json
import uuid

import run_focus_test as focus


KEYS = {
    "ctrl": 0x11, "shift": 0x10, "alt": 0x12, "insert": 0x2D,
    "esc": 0x1B, "ret": 0x0D, "tab": 0x09, "spc": 0x20,
    "left": 0x25, "right": 0x27, "up": 0x26, "down": 0x28,
    "semicolon": 0xBA, "comma": 0xBC, "minus": 0xBD, "dot": 0xBE, "slash": 0xBF,
    **{f"f{number}": 0x6F + number for number in range(1, 13)},
    **{character: ord(character.upper()) for character in "abcdefghijklmnopqrstuvwxyz0123456789"},
}


class MirroredLedger:
    def __init__(self, path, request):
        self.path = path
        self.request = request
        self.path.touch(exist_ok=False)

    def sync(self):
        reply = self.request("read", offset=self.path.stat().st_size)
        if reply["segment"]:
            with self.path.open("ab") as output:
                output.write(base64.b64decode(reply["segment"], validate=True))

    def open(self, mode, buffering):
        return ReadableLedger(self, self.path.open(mode, buffering=buffering))

    def stat(self):
        self.sync()
        return self.path.stat()

    def is_file(self):
        return self.path.is_file()

    def read_text(self, **arguments):
        self.sync()
        return self.path.read_text(**arguments)


class ReadableLedger:
    def __init__(self, mirror, stream):
        self.mirror = mirror
        self.stream = stream

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.stream.close()

    def seek(self, offset):
        self.stream.seek(offset)

    def read(self):
        self.mirror.sync()
        return self.stream.read()


class HypervTransport:
    def __init__(self, process):
        self.process = process
        self.serial = MirroredLedger(focus.ROOT / f"hyperv-ledger-{uuid.uuid4().hex[:12]}.log", self.request)

    def request(self, command, **arguments):
        self.process.stdin.write(json.dumps({"command": command, **arguments}) + "\n")
        self.process.stdin.flush()
        response = self.process.stdout.readline()
        if not response:
            raise RuntimeError(f"Hyper-V worker stopped during {command}")
        reply = json.loads(response)
        if not reply["ok"]:
            raise RuntimeError(reply["error"])
        return reply

    def check_health(self, run_id):
        self.request("health")

    def key(self, *codes):
        modifiers = codes[:-1]
        events = [("PressKey", key) for key in modifiers]
        events.append(("TypeKey", codes[-1]))
        events.extend(("ReleaseKey", key) for key in reversed(modifiers))
        self.send_events(events)

    def send_events(self, events):
        self.request("keyboard", events=[{"method": method, "code": KEYS[key]}
                                         for method, key in events])

    def key_transition(self, code, *, down):
        self.send_events([("PressKey" if down else "ReleaseKey", code)])

    def drive(self, action, held):
        focus.drive_keys(self, action, held)

    def release(self, held):
        for code in sorted(held):
            self.key_transition(code, down=False)
            held.remove(code)

    def run_media(self, run_id, media, *, wasapi=False):
        candidate = json.loads((focus.ROOT / f"candidate-{run_id}.json").read_text(encoding="ascii"))
        offset = self.serial.stat().st_size
        if media.resolve(strict=True).parent != focus.ROOT or media.name != f"test-{run_id}.iso":
            raise ValueError("The test payload must be a run ISO in the Hyper-V workspace")
        self.request("mount", media=media.name)
        print(f"Mounted test {run_id} in the isolated guest.", flush=True)
        try:
            return focus.monitor(run_id, offset, candidate, wasapi=wasapi, transport=self)
        finally:
            self.request("eject")


def check_desktop(ledger):
    if "NAL_BOOT Hyper-V ledger desktop ready" not in ledger.read_text(encoding="ascii"):
        raise RuntimeError("The interactive test bootstrap did not confirm the Hyper-V ledger")
