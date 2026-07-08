pipeline {
    agent any

    parameters {
        choice(name: 'MDM_PLATFORM', choices: ['kandji', 'jumpcloud'], description: 'Target MDM platform')
        choice(name: 'ROLLOUT_STAGE', choices: ['pilot', 'ring1', 'ring2', 'full'], description: 'Rollout stage to deploy')
        booleanParam(name: 'DRY_RUN', defaultValue: true, description: 'Dry run — validate without pushing')
    }

    environment {
        KANDJI_API_TOKEN  = credentials('kandji-api-token')
        JUMPCLOUD_API_KEY = credentials('jumpcloud-api-key')
        PIPELINE_RUN_ID   = "run-${BUILD_NUMBER}-${new Date().format('yyyyMMdd')}"
        LOG_OUTPUT_DIR    = "/var/log/mdm-pipeline"
    }

    stages {

        stage('Validate Config') {
            steps {
                echo "Validating MDM configs before deploy..."
                sh """
                    python3 scripts/validate_config.py \
                        --platform ${params.MDM_PLATFORM} \
                        --stage ${params.ROLLOUT_STAGE}
                """
            }
        }

        stage('Check Rollout Gate') {
            steps {
                echo "Checking rollout gate for stage: ${params.ROLLOUT_STAGE}"
                sh """
                    python3 scripts/rollout_gates.py \
                        --stage ${params.ROLLOUT_STAGE} \
                        --run-id ${PIPELINE_RUN_ID}
                """
            }
        }

        stage('Push Config to MDM') {
            when {
                expression { params.DRY_RUN == false }
            }
            steps {
                echo "Pushing config to ${params.MDM_PLATFORM} — stage: ${params.ROLLOUT_STAGE}"
                sh """
                    ansible-playbook ansible/roles/mdm_push/tasks/main.yml \
                        -i ansible/inventory/${params.ROLLOUT_STAGE}.yml \
                        --extra-vars "mdm_platform=${params.MDM_PLATFORM} pipeline_run_id=${PIPELINE_RUN_ID} dry_run=false"
                """
            }
        }

        stage('Dry Run') {
            when {
                expression { params.DRY_RUN == true }
            }
            steps {
                echo "Dry run — validating without pushing to MDM"
                sh """
                    ansible-playbook ansible/roles/mdm_push/tasks/main.yml \
                        -i ansible/inventory/${params.ROLLOUT_STAGE}.yml \
                        --extra-vars "mdm_platform=${params.MDM_PLATFORM} pipeline_run_id=${PIPELINE_RUN_ID} dry_run=true"
                """
            }
        }

        stage('Generate Report') {
            steps {
                echo "Generating deployment report..."
                sh """
                    python3 scripts/report_generator.py \
                        --run-id ${PIPELINE_RUN_ID} \
                        --stage ${params.ROLLOUT_STAGE} \
                        --platform ${params.MDM_PLATFORM}
                """
            }
        }

    }

    post {
        success {
            echo "Pipeline completed successfully for run: ${PIPELINE_RUN_ID}"
        }
        failure {
            echo "Pipeline failed — check logs at ${LOG_OUTPUT_DIR}/${PIPELINE_RUN_ID}.json"
            sh "python3 scripts/report_generator.py --run-id ${PIPELINE_RUN_ID} --status failed"
        }
    }
}
