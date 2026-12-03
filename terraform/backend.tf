# ==============================================================================
# S3 Remote State Backend (Partial Config — không hardcode Bucket / Account ID)
# Truyền bucket & region qua -backend-config khi chạy terraform init:
#   terraform init -reconfigure \
#     -backend-config="bucket=${TF_STATE_BUCKET}" \
#     -backend-config="region=us-east-1"
# ==============================================================================
terraform {
  backend "s3" {
    key          = "nt548-lab2/terraform.tfstate"
    encrypt      = true
    use_lockfile = true
  }
}
