pipeline {
    agent any

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
    }

    triggers {
        githubPush()
    }

    environment {
        EMAIL_TO   = 'your.email@gmail.com'   // CHANGE THIS
        APP_PORT   = '5000'
        TEST_IMAGE = "taskapp-tests:${BUILD_NUMBER}"
    }

    stages {
        stage('1. Code Linting') {
            steps {
                deleteDir()
                checkout scm
                sh 'mkdir -p reports'
                script {
                    docker.image('python:3.12-slim').inside {
                        sh '''
                            python -m venv .venv
                            .venv/bin/pip install --no-cache-dir flake8==7.4.1
                            .venv/bin/flake8 app tests --count \
                                --output-file=reports/flake8.txt --tee
                        '''
                    }
                }
            }
            post {
                always {
                    recordIssues(tools: [flake8(pattern: 'reports/flake8.txt')])
                }
            }
        }

        stage('2. Code Build') {
            steps {
                script {
                    docker.image('python:3.12-slim').inside {
                        sh '''
                            .venv/bin/pip install --no-cache-dir -r app/requirements.txt
                            .venv/bin/pip check
                            .venv/bin/python -m compileall -q app tests
                        '''
                    }
                }
            }
        }

        stage('3. Containerized Deployment') {
            steps {
                sh '''
                    docker compose build web
                    docker compose up -d --remove-orphans
                    curl --retry 20 --retry-delay 3 --retry-all-errors -fsS \
                        http://localhost:$APP_PORT/health
                    docker compose ps
                '''
            }
        }

        stage('4. Containerized Selenium Testing') {
            steps {
                script {
                    docker.build(env.TEST_IMAGE, 'tests')
                }
                sh '''
                    docker run --rm \
                        --network taskapp_default \
                        --shm-size=1g \
                        --user "$(id -u):$(id -g)" \
                        -e HOME=/tmp \
                        -e APP_URL=http://web:5000 \
                        -v "$WORKSPACE/reports:/reports" \
                        "$TEST_IMAGE"
                '''
            }
        }
    }

    // Stage 5: Email Notification. A post block runs after success AND failure.
    post {
        always {
            script {
                sh 'mkdir -p reports'
                if (!fileExists('reports/report.xml')) {
                    writeFile file: 'reports/report.xml', text: '''<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="selenium" tests="1" failures="0" errors="0" skipped="1">
  <testcase classname="pipeline" name="selenium_tests_not_run">
    <skipped message="Pipeline stopped before the Selenium tests produced a report"/>
  </testcase>
</testsuite>
'''
                }
            }
            junit 'reports/report.xml'
            archiveArtifacts artifacts: 'reports/**', fingerprint: true
            emailext(
                to: env.EMAIL_TO,
                subject: "${env.JOB_NAME} - Build #${env.BUILD_NUMBER} - ${currentBuild.currentResult}",
                body: """Pipeline: ${env.JOB_NAME}
Build number: ${env.BUILD_NUMBER}
Status: ${currentBuild.currentResult}
Build URL: ${env.BUILD_URL}

The Selenium JUnit report (report.xml) is attached.
""",
                attachmentsPattern: 'reports/report.xml'
            )
            sh 'docker rmi "$TEST_IMAGE" || true'
        }
    }
}
