# Automated CI/CD Pipeline for a Student Management System Using Jenkins and Docker

A complete full-stack + DevOps college mini-project that builds a responsive **Student Management System** (Flask + MySQL + Bootstrap 5) and automates testing, containerization, and deployment using **GitHub, Jenkins, and Docker**.

---

## Table of Contents

1. [Project Objective](#project-objective)
2. [Technology Stack](#technology-stack)
3. [Architecture & CI/CD Workflow](#architecture--cicd-workflow)
4. [Project Structure](#project-structure)
5. [Features & API Endpoints](#features--api-endpoints)
6. [Prerequisites & Installation](#prerequisites--installation)
7. [Running Locally (Docker Compose)](#running-locally-docker-compose)
8. [Running Without Docker (Local Python + MySQL)](#running-without-docker-local-python--mysql)
9. [Running Automated Tests](#running-automated-tests)
10. [Connecting GitHub to Jenkins & Setting Up the CI/CD Pipeline](#connecting-github-to-jenkins--setting-up-the-cicd-pipeline)
11. [Troubleshooting Common Errors](#troubleshooting-common-errors)

---

## Project Objective

- Build a functional, modern web application to manage student academic records (Create, Read, Update, Delete, Search, Filter).
- Containerize the application and MySQL database using **Docker** and **Docker Compose**.
- Implement an automated **Jenkins CI/CD pipeline** (`Jenkinsfile`) that checks out code from GitHub, installs dependencies, runs `pytest` automated tests, builds a versioned Docker image, deploys containers locally, and verifies `/health`.

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | HTML5, CSS3, JavaScript (ES6 Fetch API), Bootstrap 5.3, Bootstrap Icons |
| **Backend** | Python 3.11, Flask 3.0, Gunicorn |
| **Database** | MySQL 8.0 (`PyMySQL` + `cryptography`; SQLite in-memory mode for isolated unit tests) |
| **Testing** | `pytest` (unit & API integration tests with JUnit XML reporting) |
| **Containerization** | Docker, Docker Compose |
| **CI/CD & SCM** | Git, GitHub, Jenkins (Declarative Pipeline) |

---

## Architecture & CI/CD Workflow

### Application Architecture

```text
+-----------------------+       HTTP/JSON       +------------------------+       PyMySQL       +----------------------+
|  Browser Dashboard    | <-------------------> |  Flask App (Gunicorn)  | <-------------------> |   MySQL 8.0 Server   |
|  Bootstrap 5 + JS     |      Port 5000        |  Port 5000             |      Port 3306        |   (sms-mysql)        |
+-----------------------+                       +------------------------+                       +----------------------+
```

### CI/CD Pipeline Flow

```text
[Developer Git Push]
        |
        v
[GitHub Repository] --(Webhook / Poll SCM)--> [Jenkins Pipeline]
                                                    |
                    +-------------------------------+-------------------------------+
                    |                               |                               |
                    v                               v                               v
        1. Checkout Source Code         2. Install Dependencies        3. Run Automated Tests
           (git clone/pull)                (venv + pip install)           (pytest + JUnit XML)
                                                                                    |
                    +-------------------------------+-------------------------------+
                    |                               |
                    v                               v
        4. Build Docker Image           5. Deploy Application
           (docker build :BUILD_NUMBER)    (docker compose up -d + /health check)
```

---

## Project Structure

```text
student-management-cicd/
├── app/
│   ├── __init__.py              # Flask app factory, error handlers, startup DB init
│   ├── config.py                # Development, Testing, and Production configurations
│   ├── db.py                    # MySQL/SQLite connection helper, retry logic, health check
│   ├── models.py                # Input validation & Student CRUD + stats queries
│   ├── routes.py                # Dashboard view, /health endpoint, and REST API routes
│   ├── static/
│   │   ├── css/style.css        # Clean blue-and-white theme styles
│   │   └── js/main.js           # Client-side validation, live search, CRUD modals, toasts
│   ├── templates/
│   │   ├── index.html           # Responsive Bootstrap 5 Student Management Dashboard
│   │   └── login.html           # Faculty/Admin sign-in page
├── database/
│   └── init.sql                 # MySQL tables (students, attendance_logs) + seed data
├── scripts/
│   └── wait_for_health.py       # Post-deploy health verification script for Jenkins
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures (authenticated & anon clients)
│   ├── test_validation.py       # Unit tests for field validation & normalization
│   └── test_routes.py           # Integration tests for auth, CRUD, attendance, photos, CSV
├── .dockerignore
├── .env.example
├── .flake8
├── .gitignore
├── docker-compose.yml           # Orchestrates MySQL 8.0 and Flask web containers
├── Dockerfile                   # Production Python 3.11-slim + Gunicorn container image
├── Jenkinsfile                  # Declarative CI/CD pipeline (lint, security, test, build, deploy)
├── pytest.ini
├── requirements.txt
├── run.py
└── README.md
```

---

## Features & API Endpoints

### Dashboard Features

- **Faculty/Admin Authentication**: Session-protected portal (`/login`, default credentials `admin` / `admin123`, configurable in `.env`).
- **KPI Summary Cards & Live Charts**: Total Students, Average Attendance (with low-attendance alert count), Average CGPA, Honors Students (`CGPA >= 8.5`), Top Performer Spotlight, Department bar chart, and CGPA tiers doughnut chart.
- **Student Photo Upload**: Upload circular profile photos (`PNG, JPG, WEBP, GIF` up to 2 MB) with live preview and persistent Docker volume storage.
- **Daily Attendance Register & History**: Mark daily `Present`/`Absent` attendance in bulk (`attendance_logs` MySQL table with foreign key to `students`), auto-recalculating each student's attendance percentage, plus quick per-student attendance slider and history view.
- **Guardian Absent SMS Alerts**: Whenever a student is marked `Absent` in the Daily Attendance Register, an absent SMS alert is automatically sent to their `guardian_phone` (via built-in Simulated SMS Gateway logged in `notification_logs` and viewable under **SMS Alerts**, or via real **Twilio SMS** when configured in `.env`).
- **Full CRUD, Search, Sort, Pagination & CSV Export**: Search by Name/USN, filter by Department, Semester, or Attendance (`< 75%` / `>= 75%`), sort, paginate, inspect full profiles, and export filtered CSV reports.
- **Health Status Badge**: Navbar indicator polling `/health` for database connectivity.

### REST API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET/POST` | `/login`, `/logout` | Faculty/Admin session authentication |
| `GET` | `/` | Renders the Student Management Dashboard (auth required) |
| `GET` | `/health` | Public service & DB connectivity status (`200` / `503`) |
| `GET` | `/api/students` | Lists filtered/sorted students & dashboard analytics |
| `GET` | `/api/students/export` | Downloads filtered student records as CSV |
| `GET` | `/api/students/<id>` | Fetches a single student by ID |
| `GET` | `/api/students/<id>/attendance-history` | Fetches recent daily attendance logs for a student |
| `POST` | `/api/students` | Registers a new student (JSON or multipart with photo) |
| `PUT` | `/api/students/<id>` | Updates student details and/or photo |
| `PATCH` | `/api/students/<id>/attendance` | Quick-updates a student's attendance percentage |
| `GET` | `/api/attendance?date=` | Fetches daily attendance register for a date |
| `POST` | `/api/attendance/bulk` | Saves daily register, recalculates %, & sends guardian absent alerts |
| `GET` | `/api/notifications` | Lists recent guardian absent SMS notification logs |
| `DELETE` | `/api/students/<id>` | Deletes a student record and uploaded photo |

---

## Prerequisites & Installation

### 1. Install Git
- **Windows**: Download from [git-scm.com](https://git-scm.com/download/win) and run the installer.
- **Ubuntu/Debian**:
  ```bash
  sudo apt update && sudo apt install -y git
  ```
- Verify: `git --version`

### 2. Install Docker & Docker Compose
- **Windows / macOS**: Install **Docker Desktop** from [docker.com](https://www.docker.com/products/docker-desktop/). Ensure WSL 2 is enabled on Windows and Docker Desktop is running.
- **Ubuntu/Debian**:
  ```bash
  sudo apt update
  sudo apt install -y docker.io docker-compose-v2
  sudo systemctl enable --now docker
  sudo usermod -aG docker $USER
  ```
- Verify:
  ```bash
  docker --version
  docker compose version
  ```

### 3. Install Python 3.11+ (for local dev & Jenkins test stage)
- **Windows**: Install from [python.org](https://www.python.org/downloads/) (check **"Add Python to PATH"**).
- **Ubuntu/Debian**:
  ```bash
  sudo apt update && sudo apt install -y python3 python3-venv python3-pip
  ```

### 4. Install & Start Jenkins

#### Option A: Native Installation (Ubuntu/Debian)
```bash
sudo apt update && sudo apt install -y fontconfig openjdk-17-jre
curl -fsSL https://pkg.jenkins.io/debian-stable/jenkins.io-2023.key | sudo tee /usr/share/keyrings/jenkins-keyring.asc > /dev/null
echo deb [signed-by=/usr/share/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/ | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo apt update && sudo apt install -y jenkins
sudo usermod -aG docker jenkins
sudo systemctl enable --now jenkins
```
Access Jenkins at `http://localhost:8080` and retrieve the initial admin password:
```bash
sudo cat /var/lib/jenkins/secrets/initialAdminPassword
```

#### Option B: Native Installation (Windows)
1. Install **Java 17 (LTS)** (e.g., Eclipse Temurin JDK 17).
2. Download the Jenkins Windows installer (`.msi`) from [jenkins.io/download](https://www.jenkins.io/download/).
3. Run the installer, open `http://localhost:8080`, unlock Jenkins using the password from `C:\ProgramData\Jenkins\.jenkins\secrets\initialAdminPassword`, and choose **Install suggested plugins**.

---

## Running Locally (Docker Compose)

1. Navigate to the project folder:
   ```bash
   cd student-management-cicd
   ```
2. *(Optional)* Copy `.env.example` to `.env` and customize passwords/ports:
   ```bash
   cp .env.example .env
   ```
3. Build and start MySQL + Flask containers:
   ```bash
   docker compose up -d --build
   ```
4. Check container status and logs:
   ```bash
   docker compose ps
   docker compose logs -f web
   ```
5. Open the dashboard in your browser:
   - **Dashboard**: `http://localhost:5000`
   - **Health Endpoint**: `http://localhost:5000/health`
6. Stop containers when finished:
   ```bash
   docker compose down
   ```
   *(Use `docker compose down -v` if you want to wipe the MySQL volume and re-run `database/init.sql`.)*

---

## Running Without Docker (Local Python + MySQL)

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Linux/macOS:
   source .venv/bin/activate
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Load `database/init.sql` into your local MySQL server:
   ```bash
   mysql -u root -p < database/init.sql
   ```
4. Copy `.env.example` to `.env` and update `DB_USER`, `DB_PASSWORD`, `DB_HOST=localhost`.
5. Run the Flask server:
   ```bash
   python run.py
   ```
   Open `http://localhost:5000`.

---

## Running Automated Tests

The test suite uses an isolated in-memory SQLite database via `TestingConfig` (`app/config.py`), so tests run fast in CI without needing a running MySQL server.

```bash
# Run all unit and integration tests
pytest

# Run with JUnit XML report generation (as used in Jenkins)
pytest --junitxml=test-results/results.xml
```

---

## Connecting GitHub to Jenkins & Setting Up the CI/CD Pipeline

### Step 1: Push the Project to GitHub
```bash
git init
git add .
git commit -m "Initial commit: Student Management System with Jenkins and Docker CI/CD"
git branch -M main
git remote add origin https://github.com/<your-username>/student-management-cicd.git
git push -u origin main
```

### Step 2: Configure Jenkins Plugins
In **Manage Jenkins -> Plugins -> Available plugins**, verify these are installed:
- **Git**
- **Pipeline**
- **JUnit**
- **Docker Pipeline** (optional, CLI `docker` commands work directly when Docker is installed on the agent)

### Step 3: Create the Pipeline Job in Jenkins
1. Open Jenkins (`http://localhost:8080`) -> click **New Item**.
2. Enter name `student-management-cicd`, select **Pipeline**, and click **OK**.
3. Under **Triggers**:
   - For automatic builds on every GitHub push (if Jenkins is reachable via public URL/ngrok): check **GitHub hook trigger for GITScm polling**.
   - For local-only setups without a public IP: check **Poll SCM** and enter `* * * * *` (checks GitHub every minute for new commits).
4. Under **Pipeline**:
   - **Definition**: `Pipeline script from SCM`
   - **SCM**: `Git`
   - **Repository URL**: `https://github.com/<your-username>/student-management-cicd.git`
   - **Branch Specifier**: `*/main`
   - **Script Path**: `Jenkinsfile`
5. Click **Save** and click **Build Now** to run the pipeline.

### Step 4: Optional GitHub Webhook Setup
If Jenkins is exposed via a public IP or `ngrok http 8080`:
1. Go to your GitHub repo -> **Settings -> Webhooks -> Add webhook**.
2. **Payload URL**: `http://<your-jenkins-host>:8080/github-webhook/`
3. **Content type**: `application/json`
4. **Events**: `Just the push event` -> click **Add webhook**.

---

## Troubleshooting Common Errors

| Error / Issue | Cause | Fix |
| :--- | :--- | :--- |
| `permission denied while trying to connect to the Docker daemon socket` | Jenkins user is not in the `docker` group (Linux) | Run `sudo usermod -aG docker jenkins && sudo systemctl restart jenkins` |
| `'cryptography' package is required for sha256_password` | MySQL 8 uses `caching_sha2_password` | Ensure `cryptography` is installed from `requirements.txt` |
| `Can't connect to MySQL server on 'db'` | Flask started before MySQL finished initialization | `docker-compose.yml` uses `service_healthy` + `app/db.py` retries automatically; inspect `docker compose logs db` |
| Port `5000` or `3306` already in use | Another local service or old container is bound to the port | Change `APP_PORT=5001` in `.env` or stop conflicting service/container (`docker compose down`) |
| Windows `python` opens Microsoft Store or fails in Jenkins | Windows App Execution Alias or Python not in system PATH | Disable Python App Execution Aliases in Windows Settings and install Python for all users |
| MySQL `init.sql` changes didn't apply | Existing `mysql_data` volume already initialized | Run `docker compose down -v && docker compose up -d --build` |
