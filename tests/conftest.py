import os
import sys

# Isolated in-memory-ish DB and fake settings for every test run
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + os.path.join(os.path.dirname(__file__), "..", "data", "test.db")
os.environ["BOT_TOKEN"] = "123456:TEST"
os.environ["ADMIN_ID"] = "1000"
# Most tests cover the paid plans; tests/test_free_mode.py switches payments off
os.environ["PAYMENTS_ENABLED"] = "1"
# Most tests run with the bot open to everyone; tests/test_access.py covers private mode
os.environ["ACCESS_MODE"] = "open"
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
