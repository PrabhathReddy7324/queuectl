`
---

# 🧰 **QueueCTL - Background Job Queue System**

A **CLI-based background job queue system** built in **Python**, designed to manage background jobs with worker processes, automatic retries, exponential backoff, and a Dead Letter Queue (DLQ).
Built as part of the **QueueCTL Backend Developer Internship Assignment**.

---

## ⚙️ **Tech Stack**

* **Language:** Python 3.10+
* **Database:** SQLite (persistent job storage)
* **CLI Framework:** Click
* **Concurrency:** Multiprocessing
* **Storage Format:** SQLite + JSON serialization

---

## 🎯 **Features**

✅ Enqueue and manage background jobs
✅ Run multiple worker processes in parallel
✅ Automatic retry with exponential backoff
✅ Dead Letter Queue for permanently failed jobs
✅ Persistent storage (survives restarts)
✅ Configurable retry count and backoff base
✅ Graceful worker shutdown
✅ Easy-to-use CLI (`queuectl`)

---

## 🧩 **Architecture Overview**

### **Core Components**

| Component             | Description                                                                    |
| --------------------- | ------------------------------------------------------------------------------ |
| `queuectl/models.py`  | Defines the Job model (id, command, state, retries, timestamps).               |
| `queuectl/storage.py` | SQLite persistence layer for jobs and configuration.                           |
| `queuectl/worker.py`  | Worker process that executes commands and updates job state.                   |
| `queuectl/cli.py`     | CLI interface using Click for all commands (`enqueue`, `worker`, `dlq`, etc.). |

---

### **Job Lifecycle**

| **State**    | **Description**                           |
| ------------ | ----------------------------------------- |
| `pending`    | Waiting to be picked up by a worker       |
| `processing` | Currently being executed                  |
| `completed`  | Successfully executed                     |
| `failed`     | Failed but will be retried (with backoff) |
| `dead`       | Permanently failed, moved to DLQ          |

---

### **Retry and Backoff**

Failed jobs retry automatically using **exponential backoff**:

```
delay = base ^ attempts  # e.g., base=2 → 2, 4, 8, 16 seconds
```

After exceeding `max_retries`, jobs move to the **Dead Letter Queue (DLQ)**.

---

## 🏗️ **Project Setup (Linux)**

### 1️⃣ Clone the repository

```bash
git clone https://github.com/<your-username>/queuectl.git
cd queuectl
```

### 2️⃣ Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3️⃣ Install dependencies

```bash
pip install -r requirements.txt
```

### 4️⃣ Install the package (for CLI command)

```bash
pip install -e .
```

---

## 💻 **Usage**

You can run commands either as:

```bash
python -m queuectl.cli <command>
```

or (after installing with `pip install -e .`):

```bash
queuectl <command>
```

---

### 🧱 **Basic Commands**

#### 🟢 Enqueue a Job

```bash
queuectl enqueue '{"command":"echo Hello World","max_retries":3,"id":"job1"}'
```

#### 🧵 Start Workers

```bash
queuectl worker start --count 2
```

Press **Ctrl + C** to gracefully stop workers.

#### 📊 View Status

```bash
queuectl status
```

#### 📋 List Jobs by State

```bash
queuectl list --state pending
```

#### 💀 View Dead Letter Queue

```bash
queuectl dlq list
```

#### 🔁 Retry a DLQ Job

```bash
queuectl dlq retry job1
```

#### ⚙️ Configuration

```bash
queuectl config set max-retries 3
queuectl config set backoff-base 2
queuectl config get backoff-base
```

---

## 🧪 **Testing**

### Quick Smoke Test

Run the built-in smoke test script:

```bash
chmod +x tests/smoke_test.sh
./tests/smoke_test.sh
```

This test:

1. Resets the database
2. Enqueues a success job (`ok`) and a failing job (`bad`)
3. Starts a worker
4. Confirms that the failing job moves to DLQ

---

## 🗃️ **Persistence**

* Job data is stored in `queuectl.db` (SQLite).
* The database is created automatically on first run.
* Jobs persist even after program restarts.

You can inspect it manually:

```bash
sqlite3 queuectl.db "SELECT id, state, attempts, command FROM jobs;"
```

---

## 🧠 **Assumptions & Trade-offs**

| Aspect                | Decision                                                         |
| --------------------- | ---------------------------------------------------------------- |
| **Storage**           | SQLite for simplicity and reliability.                           |
| **Locking**           | SQLite `BEGIN IMMEDIATE` transactions prevent double-processing. |
| **Concurrency**       | Multiprocessing for true parallel execution.                     |
| **Backoff**           | Exponential (configurable base).                                 |
| **Graceful Shutdown** | Workers complete current job before exiting.                     |

---

## 🧰 **Project Structure**

```
queuectl/
├─ queuectl/
│  ├─ __init__.py
│  ├─ cli.py
│  ├─ models.py
│  ├─ storage.py
│  ├─ worker.py
│  └─ config.py (optional)
├─ tests/
│  └─ smoke_test.sh
├─ requirements.txt
├─ pyproject.toml
├─ README.md
└─ queuectl.db (created at runtime)
```

---

## 📊 **Example Job Flow**

1. **Enqueue Job** → Stored in SQLite as `pending`
2. **Worker picks up job** → state = `processing`
3. **Command executes** via subprocess
4. * Success → state = `completed`
   * Fail → state = `failed`, schedule retry (with `run_after`)
5. After retries exhausted → state = `dead` (DLQ)

---

## 🧩 **Example Job Record**

```json
{
  "id": "job1",
  "command": "echo 'Hello World'",
  "state": "completed",
  "attempts": 1,
  "max_retries": 3,
  "created_at": "2025-11-04T10:30:00Z",
  "updated_at": "2025-11-04T10:30:02Z"
}
```

---

## ✅ **Checklist**

| Requirement           | Implemented |
| --------------------- | ----------- |
| Enqueue / manage jobs | ✅           |
| Worker execution      | ✅           |
| Retry with backoff    | ✅           |
| Dead Letter Queue     | ✅           |
| Persistent storage    | ✅           |
| Multiple workers      | ✅           |
| Configuration via CLI | ✅           |
| Graceful shutdown     | ✅           |
| Documentation         | ✅           |
| Smoke test            | ✅           |






