# Task Manager - Jenkins CI/CD assignment (CSC336)

Flask web application with a PostgreSQL database, containerised with Docker and
delivered by a Jenkins declarative pipeline.

    app/                 application source and its Dockerfile
    tests/               Selenium test cases and their Dockerfile
    docker-compose.yml   web and database containers
    Jenkinsfile          CI/CD pipeline

Run locally: `docker compose up -d --build`, then open http://localhost:5000
