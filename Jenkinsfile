def runCmd(String unixCmd, String winCmd = null) {
    if (isUnix()) {
        sh unixCmd
    } else {
        bat(winCmd ?: unixCmd)
    }
}

pipeline {
    agent any

    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    environment {
        IMAGE_NAME     = 'student-management-system'
        IMAGE_TAG      = "${env.BUILD_NUMBER}"
        VENV_DIR       = '.venv'
        // Optional: set DOCKERHUB_REPO (e.g. 'youruser/student-management-system') and
        // add a Jenkins 'Username with password' credential with ID 'dockerhub-creds' to push.
        DOCKERHUB_REPO = ''
    }

    stages {
        stage('Checkout Source Code') {
            steps {
                echo 'Checking out source code from repository...'
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                echo 'Setting up Python virtual environment and installing dependencies...'
                runCmd(
                    """
                    python3 -m venv ${VENV_DIR}
                    ${VENV_DIR}/bin/pip install --upgrade pip
                    ${VENV_DIR}/bin/pip install -r requirements.txt
                    """,
                    """
                    python -m venv ${VENV_DIR}
                    ${VENV_DIR}\\Scripts\\pip install --upgrade pip
                    ${VENV_DIR}\\Scripts\\pip install -r requirements.txt
                    """
                )
            }
        }

        stage('Code Quality & Security Scan') {
            steps {
                echo 'Running flake8 lint checks and bandit security scan...'
                runCmd(
                    """
                    ${VENV_DIR}/bin/flake8 app tests run.py
                    ${VENV_DIR}/bin/bandit -r app -ll
                    """,
                    """
                    ${VENV_DIR}\\Scripts\\flake8 app tests run.py
                    ${VENV_DIR}\\Scripts\\bandit -r app -ll
                    """
                )
            }
        }

        stage('Run Automated Tests') {
            steps {
                echo 'Executing automated pytest suite...'
                runCmd(
                    """
                    mkdir -p test-results
                    ${VENV_DIR}/bin/pytest --junitxml=test-results/results.xml
                    """,
                    """
                    if not exist test-results mkdir test-results
                    ${VENV_DIR}\\Scripts\\pytest --junitxml=test-results\\results.xml
                    """
                )
            }
        }

        stage('Build Docker Image') {
            steps {
                echo "Building Docker image ${IMAGE_NAME}:${IMAGE_TAG}..."
                runCmd(
                    "docker build -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest ."
                )
            }
        }

        stage('Push Docker Image') {
            when {
                expression { return env.DOCKERHUB_REPO?.trim() }
            }
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DOCKER_USER', passwordVariable: 'DOCKER_PASS')]) {
                    echo "Pushing image to Docker Hub (${DOCKERHUB_REPO})..."
                    runCmd(
                        """
                        echo "\${DOCKER_PASS}" | docker login -u "\${DOCKER_USER}" --password-stdin
                        docker tag ${IMAGE_NAME}:${IMAGE_TAG} ${DOCKERHUB_REPO}:${IMAGE_TAG}
                        docker tag ${IMAGE_NAME}:latest ${DOCKERHUB_REPO}:latest
                        docker push ${DOCKERHUB_REPO}:${IMAGE_TAG}
                        docker push ${DOCKERHUB_REPO}:latest
                        docker logout
                        """,
                        """
                        echo %DOCKER_PASS% | docker login -u %DOCKER_USER% --password-stdin
                        docker tag ${IMAGE_NAME}:${IMAGE_TAG} ${DOCKERHUB_REPO}:${IMAGE_TAG}
                        docker tag ${IMAGE_NAME}:latest ${DOCKERHUB_REPO}:latest
                        docker push ${DOCKERHUB_REPO}:${IMAGE_TAG}
                        docker push ${DOCKERHUB_REPO}:latest
                        docker logout
                        """
                    )
                }
            }
        }

        stage('Deploy Application') {
            steps {
                echo 'Deploying Student Management System and MySQL with Docker Compose...'
                runCmd(
                    """
                    docker compose down --remove-orphans
                    docker compose up -d --build
                    """,
                    """
                    docker compose down --remove-orphans
                    docker compose up -d --build
                    """
                )

                echo 'Verifying live container health endpoint...'
                runCmd(
                    "${VENV_DIR}/bin/python scripts/wait_for_health.py http://127.0.0.1:5000/health",
                    "${VENV_DIR}\\Scripts\\python scripts\\wait_for_health.py http://127.0.0.1:5000/health"
                )
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'test-results/results.xml'
        }
        success {
            echo "Pipeline succeeded! Application is live at http://localhost:5000 (Build #${env.BUILD_NUMBER})"
        }
        failure {
            echo "Pipeline failed on Build #${env.BUILD_NUMBER}. Check stage logs and container logs with: docker compose logs"
        }
    }
}
