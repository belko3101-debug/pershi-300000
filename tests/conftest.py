import os
import sys

# Isolated in-memory-ish DB and fake settings for every test run
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + os.path.join(os.path.dirname(__file__), "..", "data", "test.db")
os.environ["BOT_TOKEN"] = "123456:TEST"
os.environ["ADMIN_ID"] = "1000"
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
