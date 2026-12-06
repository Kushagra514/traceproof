import os

# Tests must not start the live change watcher or the shop probe against a real cluster.
os.environ.setdefault("CHANGE_WATCH", "0")
os.environ.pop("AUTO_PROBE", None)
