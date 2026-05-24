pipeline {
    agent any

    environment {
        IMAGE_NAME = "jenkins-docker-ec2-cicd"
        CONTAINER_NAME = "fastapi_cicd_app"
        APP_PORT = "8000"
    }

    stages {
        stage('Checkout Code') {
            steps {
                echo 'Pulling code from GitHub...'
                checkout scm
            }
        }

        stage('Show Files') {
            steps {
                sh '''
                echo "Current workspace:"
                pwd
                echo "Files:"
                ls -la
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                docker build -t ${IMAGE_NAME}:${BUILD_NUMBER} .
                docker tag ${IMAGE_NAME}:${BUILD_NUMBER} ${IMAGE_NAME}:latest
                '''
            }
        }

        stage('Stop Old Container') {
            steps {
                sh '''
                docker rm -f ${CONTAINER_NAME} || true
                '''
            }
        }

        stage('Run New Container') {
            steps {
                sh '''
                docker run -d \
                  --name ${CONTAINER_NAME} \
                  -p ${APP_PORT}:8000 \
                  --restart always \
                  -e APP_ENV=production \
                  ${IMAGE_NAME}:latest
                '''
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                sleep 10
                curl -f http://localhost:${APP_PORT}/health
                '''
            }
        }
    }

    post {
        success {
            echo 'CI/CD pipeline completed successfully. Application deployed on EC2.'
        }

        failure {
            echo 'Pipeline failed. Checking Docker status...'
            sh '''
            docker ps -a
            docker logs ${CONTAINER_NAME} || true
            '''
        }
    }
}
