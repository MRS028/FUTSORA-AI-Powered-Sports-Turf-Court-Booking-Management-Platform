# Learning Notes

প্রতিটা phase-এ যা implement করেছি এবং কেন করেছি, তার নোট।

## Phase 1: Backend foundation

### 1. uv

- `uv add fastapi` package install করে এবং `pyproject.toml`-এ লিখে রাখে।
- `uv.lock`-এ exact version থাকে, তাই অন্য machine-এও একই version বসে। এজন্য lock file commit করতে হয়।
- `uv run pytest` project-এর virtual environment-এ command চালায়, আলাদা করে activate করতে হয় না।

### 2. pydantic-settings (`app/core/config.py`)

- Environment variable আর `.env` থেকে value পড়ে type অনুযায়ী যাচাই করে।
- `SecretStr` ব্যবহার করলে print বা log-এ password `**********` দেখায়। আসল value লাগলে `.get_secret_value()`।
- `env_ignore_empty=True`: `.env`-এ `KEY=` ফাঁকা থাকলে সেটাকে "নেই" ধরা হয়।
- **Fail fast:** config ভুল হলে app চালুই হবে না। অর্ধেক চালু হয়ে পরে payment-এর সময় ভাঙার চেয়ে এটা ভালো।
- Pydantic-এর error message-এ input value থাকতে পারে, তাই নিজে message বানিয়ে শুধু নাম আর কারণ দেখাচ্ছি।
- `@lru_cache` দেওয়ায় settings একবারই load হয়।

### 3. Custom exception আর global handler

- Service layer HTTP নিয়ে ভাবে না, শুধু `raise NotFoundError()` করে।
- `exception_handlers.py` সেটাকে status code আর JSON-এ বদলায়। ফলে সব error একই format-এ আসে।
- অজানা error হলে user পায় শুধু "Something went wrong", আর পুরো traceback যায় log-এ।
- Validation error-এ user-এর পাঠানো value ফেরত দিই না, কারণ সেখানে password থাকতে পারে।
- **401 বনাম 403:** 401 মানে "তুমি কে আমি জানি না", 403 মানে "চিনি, কিন্তু অনুমতি নেই"।

### 4. Async SQLAlchemy (`app/core/database.py`)

- **Engine** connection pool ধরে রাখে, পুরো app-এ একটাই।
- **Session** হলো একটা কাজের unit, প্রতি request-এ নতুন একটা।
- `get_db_session` একটা dependency, `yield`-এর পরে session নিজে থেকে বন্ধ হয়।
- `pool_pre_ping=True` ব্যবহারের আগে connection বেঁচে আছে কিনা দেখে।
- `hide_parameters=True` SQL error log-এ user data যেতে দেয় না।

### 5. Health বনাম Readiness

- `/health`: process চলছে কিনা।
- `/health/ready`: database-ও পাওয়া যাচ্ছে কিনা (`SELECT 1`)। না পেলে 503।

### 6. Testing

- `app.dependency_overrides` দিয়ে আসল database session-এর বদলে fake session দেওয়া যায়। Dependency injection-এর বড় সুবিধা এটা।
- `httpx.ASGITransport` দিয়ে server চালু না করেই API test করা যায়।
- Test যেন কারো আসল `.env`-এর উপর নির্ভর না করে, তাই `Settings(_env_file=None)`।

### Viva-র জন্য প্রশ্ন

**Controller, service, repository আলাদা কেন?** HTTP, business rule আর database query আলাদা থাকলে একটা বদলালে অন্যটা ভাঙে না, আর একই service REST API ও MCP দুই জায়গায় ব্যবহার করা যায়।

**`create_all()` না দিয়ে Alembic কেন?** `create_all()` শুধু নতুন table বানায়, পুরনো table-এর পরিবর্তন করতে পারে না। Alembic প্রতিটা schema change-এর history রাখে।

## আগে থেকে জেনে রাখা (পরের phase-এর design)

- **Double booking:** শুধু আগে check করলে হয় না, দুইটা request একসাথে এলে দুটোই "খালি" দেখতে পারে। তাই PostgreSQL exclusion constraint দিয়ে database নিজেই আটকাবে।
- **Payment:** success URL-এ redirect মানেই payment সফল না। Backend নিজে SSLCommerz Validation API দিয়ে amount, currency আর transaction ID মিলিয়ে দেখবে।
