// BookNest CI/CD
// Code -> CQA -> Image -> Scan -> Quality Gate -> Registry -> Deploy (Docker stack)
//
// Agent requirements: Docker Engine with Compose v2, Docker Swarm initialised once
// (`docker swarm init`), curl, and a Docker Hub credential with the ID below.

pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
    }

    parameters {
        string(name: 'IMAGE_PREFIX', defaultValue: 'dockerhub-user/booknest',
               description: 'Registry prefix for the images, e.g. <dockerhub-user>/booknest')
        choice(name: 'GATE_SEVERITY', choices: ['HIGH,CRITICAL', 'CRITICAL'],
               description: 'Severities that block the quality gate')
        booleanParam(name: 'SKIP_DEPLOY', defaultValue: false,
                     description: 'Build, scan and push without deploying the stack')
    }

    environment {
        DOCKERHUB_CREDENTIALS = 'dockerhub-credentials'
        IMAGE_PREFIX = "${params.IMAGE_PREFIX}"
        IMAGE_TAG = "${BUILD_NUMBER}"
        GATE_SEVERITY = "${params.GATE_SEVERITY}"
        STACK_NAME = 'booknest'
    }

    stages {
        stage('Code') {
            steps {
                sh '''
                    set -euo pipefail
                    echo "Repository: $(git config --get remote.origin.url || echo local)"
                    echo "Branch:     $(git rev-parse --abbrev-ref HEAD || echo unknown)"
                    echo "Commit:     $(git rev-parse --short HEAD || echo unknown)"
                    git ls-files
                '''
            }
        }

        stage('CQA') {
            steps {
                sh '''
                    set -euo pipefail
                    docker run --rm -v "$WORKSPACE:/src" -w /src python:3.12-slim sh -c '
                        pip install --quiet --no-cache-dir flake8==7.1.1 &&
                        flake8 .
                    '
                '''
            }
        }

        stage('Image') {
            steps {
                sh '''
                    set -euo pipefail
                    if [ "${IMAGE_PREFIX}" = "dockerhub-user/booknest" ]; then
                        echo "Set the IMAGE_PREFIX parameter to <your-dockerhub-user>/booknest first." >&2
                        exit 1
                    fi
                    docker compose config --quiet
                    docker compose build
                    docker compose images
                '''
            }
        }

        stage('Scan') {
            steps {
                sh '''
                    set -euo pipefail
                    mkdir -p reports
                    for service in db auth book borrow frontend; do
                        echo "Scanning ${IMAGE_PREFIX}-${service}:${IMAGE_TAG}"
                        docker run --rm \
                            -v /var/run/docker.sock:/var/run/docker.sock \
                            -v "$WORKSPACE/reports:/reports" \
                            aquasec/trivy:latest image \
                            --scanners vuln \
                            --severity HIGH,CRITICAL \
                            --ignore-unfixed \
                            --format json \
                            --output "/reports/trivy-${service}.json" \
                            "${IMAGE_PREFIX}-${service}:${IMAGE_TAG}"
                    done
                '''
            }
        }

        stage('Quality Gate') {
            steps {
                sh '''
                    set -euo pipefail
                    docker run --rm \
                        -v "$WORKSPACE:/src" -w /src \
                        -e "GATE_SEVERITY=${GATE_SEVERITY}" \
                        python:3.12-slim python ci/quality_gate.py reports
                '''
            }
        }

        stage('Registry') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: env.DOCKERHUB_CREDENTIALS,
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh '''
                        set -euo pipefail
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker compose push
                    '''
                }
            }
        }

        stage('Deploy') {
            when { expression { return !params.SKIP_DEPLOY } }
            steps {
                sh '''
                    set -euo pipefail
                    docker stack deploy --with-registry-auth -c docker-stack.yml "$STACK_NAME"
                    docker stack services "$STACK_NAME"

                    echo "Waiting for the frontend to answer..."
                    for attempt in $(seq 1 30); do
                        if curl -fsS -o /dev/null http://127.0.0.1:5000/health; then
                            echo "BookNest is up on http://127.0.0.1:5000"
                            exit 0
                        fi
                        sleep 5
                    done
                    echo "Frontend did not answer in time." >&2
                    docker service ps "${STACK_NAME}_frontend" --no-trunc || true
                    exit 1
                '''
            }
        }
    }

    post {
        success { echo 'Pipeline finished: images pushed and stack deployed.' }
        failure { echo 'Pipeline failed. Check the stage log above.' }
        always {
            archiveArtifacts artifacts: 'reports/*.json', allowEmptyArchive: true
            sh 'docker logout || true'
        }
    }
}
