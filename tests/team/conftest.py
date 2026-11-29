import os

# Playwright sync API runs an internal asyncio event loop; allow Django ORM calls
# from test fixtures and postcondition read-back assertions in Playwright tests.
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
