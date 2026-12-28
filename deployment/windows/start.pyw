import os
from pathlib import Path

from relay.desktop import main

root = Path(__file__).resolve().parent
os.environ["RELAY_PROTEUS"] = str(root / "bin" / "proteus.exe")
main()
