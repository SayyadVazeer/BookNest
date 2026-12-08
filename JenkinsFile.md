pipeline {
    agent {
        node {
            label 'docker'
        }
    }
    stages {
        stage('code') {
            steps {
                git branch: 'main', url: 'https://github.com/SayyadVazeer/BookNest.git'
            }
        }
        stage('CQA') {
            steps{
                script {
                    def scanner = tool 'sonar'
                    withSonarQubeEnv('sonar'){
                        sh "${scanner}/bin/sonar-scanner"
                    }
                }
            }
        }
        stage('SonarGate'){
            steps{
                waitForQualityGate abortPipeline: true, credentialsId: 'sonar'
            }
        }
        stage('Image') {
            steps {
                sh '''
                docker build -t sayyadvazeer/booknest:auth auth/
                docker build -t sayyadvazeer/booknest:book book/
                docker build -t sayyadvazeer/booknest:borrow borrow/
                docker build -t sayyadvazeer/booknest:database database/
                docker build -t sayyadvazeer/booknest:frontend .
                '''
            }
        }
        stage ('Trivy') {
            steps {
                sh'''
                trivy image sayyadvazeer/booknest:auth >> trivyAuth.txt
                trivy image sayyadvazeer/booknest:book >> trivyBook.txt
                trivy image sayyadvazeer/booknest:borrow >> trivyBorrow.txt
                trivy image sayyadvazeer/booknest:database >> trivyDatabase.txt
                trivy image sayyadvazeer/booknest:frontend >> trivyfrontend.txt
                '''
            }
        }
        stage ('Rigistry') {
            steps{
                script{
                    withDockerRegistry(credentialsId: 'dockerhub') {
                                        sh '''
                                            docker push sayyadvazeer/booknest:auth
                                            docker push sayyadvazeer/booknest:book
                                            docker push sayyadvazeer/booknest:borrow
                                            docker push sayyadvazeer/booknest:database
                                            docker push sayyadvazeer/booknest:frontend
                                            '''
                    }
                }
            }
        }
        stage ('deploy') {
            steps{
                sh 'docker stack deploy -c compose.yml booknest'
            }
        }
    }
}
