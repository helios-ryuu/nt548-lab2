# ARCHITECTURE — Kiến Trúc 3 Pipeline CI/CD & DevSecOps (NT548 Lab 02)

Tài liệu này cung cấp bản thiết kế tổng thể cho **3 pipeline CI/CD & DevSecOps của Lab 02**, đồng thời **so sánh trực tiếp Lab 01 và Lab 02** để giúp Tech Lead và TV4 quy hoạch bố cục rõ ràng khi vẽ 3 sơ đồ tỉ lệ **16:9** trong **Draw.io** (kèm AWS Icons, Kubernetes Icons và DevOps Icons).

---

## 1. So Sánh Kiến Trúc Lab 01 vs Lab 02 (Góc Nhìn Khi Vẽ Sơ Đồ)

Điểm cốt lõi cần nắm trước khi mở Draw.io: **Lab 01 vẽ kiến trúc hạ tầng (Data Plane)**, còn **Lab 02 vẽ kiến trúc tự động hóa & kiểm soát bảo mật (Control Plane / CI/CD & DevSecOps)** chạy bên trên hạ tầng đó.

| Tiêu Chí | Lab 01 (`nt548-lab1`) | Lab 02 (`nt548-lab2`) | Ảnh Hưởng Đến Cách Vẽ Sơ Đồ |
| :--- | :--- | :--- | :--- |
| **Trọng tâm kiến trúc** | **Data Plane (Hạ tầng tĩnh):** VPC, Subnets, Route Tables, IGW, NAT GW + EIP, Security Groups, 2 EC2. | **Control Plane (3 Pipeline CI/CD & DevSecOps):** Tự động hóa hạ tầng Lab 01 (Câu 1 & 2) + CI/CD Microservices (Câu 3). | Lab 01 phóng to chi tiết bên trong VPC; Lab 02 **thu gọn VPC thành 1 khối đích** để nhường chỗ cho Triggers, Stages, Security Gates và Artifact/State Storage. |
| **Phạm vi môi trường** | 100% trên **AWS (`us-east-1`)**. | **Hybrid:** AWS (`us-east-1`) cho Câu 1 & Câu 2; **GitHub Actions + SonarQube Cloud + Argo CD trên Fedora `kind`** (\$0 AWS) cho Câu 3. | Lab 01 dùng 1 khung `AWS Cloud`; Lab 02 phân ranh giới rõ **Developer / GitHub → CI Runner → AWS Cloud** (Câu 1, 2) và **GitHub Actions / SonarQube Cloud / Docker Hub ↔ Fedora `kind` + Argo CD** (Câu 3). |
| **Triển khai & Quản lý State** | Chạy CLI thủ công; Terraform dùng **local state**; CFN upload S3 thủ công qua `aws s3 sync`. | Tự động qua GitHub Actions / CodeCommit; Terraform dùng **S3 Remote State (`use_lockfile = true`)**; CFN dùng **`aws cloudformation package`** đẩy tự động lên S3. | Sơ đồ Câu 1 & 2 phải thể hiện rõ **S3 Bucket đóng vai trò State/Lock/Package** nằm tách biệt bên cạnh khối VPC mục tiêu. |
| **Kiểm thử & Bảo mật (DevSecOps)** | Kiểm thử **sau triển khai** (`verify-infra.sh`: TC-01 → TC-07). | **Shift-Left Security & Quality Gates** trước/trong khi deploy: `Checkov` (Câu 1), `cfn-lint` + `Taskcat` (Câu 2), `Unit Test` + `SonarQube Cloud Quality Gate` (Câu 3). | Mỗi pipeline cần vẽ nổi bật **các cổng kiểm soát (Quality/Security Gates)** chặn luồng nếu scan FAIL (màu cam/đỏ). |
| **Ràng buộc an toàn đặc thù** | Tránh quên NAT GW + EIP gây hao ngân sách 50 USD. | **3 rủi ro mới:** (1) Stack `tCaT-*` mồ côi từ Taskcat; (2) Giới hạn IAM Learner Lab chặn CodeBuild & `LabRole` thiếu `codepipeline.amazonaws.com`; (3) **Cô lập `~/.kube/lab02-config`** khỏi cụm K8s 3-node sẵn có trên Fedora & tránh vòng lặp CI GitOps (`[skip ci]`). | Sơ đồ Câu 2 cần vẽ thêm hộp nét đứt `[AWS Native Reference — Blocked on Learner Lab]`; sơ đồ Câu 3 bắt buộc có **Bức tường cách ly (Isolation Boundary)** giữa cụm `kind` Lab 02 và cụm K8s 3-node gốc. |
| **Số lượng sơ đồ Draw.io** | **1 sơ đồ 16:9** (`architecture.drawio`). | **3 sơ đồ 16:9 độc lập** (mỗi câu 1 sơ đồ riêng: `q1-terraform-cicd`, `q2-cfn-cicd`, `q3-microservices-cicd`). | Không nhồi cả 3 câu vào 1 hình duy nhất vì sẽ rối chữ khi đưa vào Báo cáo Word. |

---

## 2. Câu 1 (3 Điểm): Kiến Trúc Pipeline Terraform + GitHub Actions + Checkov

### 2.1. Sơ Đồ Kiến Trúc (ASCII — Tỉ Lệ 16:9)

> **Quy ước luồng:** `[1]` PR / Dispatch Plan → `[2]` Merge `main` / Dispatch Apply → `[3]` Dispatch Destroy + SOP 5 Audit.

```text
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                           NT548 LAB 02 — CAU 1: TERRAFORM CI/CD & CHECKOV DEVSECOPS (16:9)                                                 |
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                                                                                                                            |
|  +------------------------+       +----------------------------------------+       +--------------------------------------------------------------------+  |
|  | [ICON: User]           |       | [ICON: GitHub]                         |       | [ICON: AWS Cloud] Region: us-east-1 | Account: 883920785893        |  |
|  | Developer / Tech Lead  |       | Repo: nt548-lab2                       |       |                                                                    |  |
|  |                        |       |  - terraform/ (.checkov.yml, *.tf)     |       |  +--------------------------------------------------------------+  |  |
|  | [1] PR -> main         |------>|  - .github/workflows/terraform.yml     |       |  | [ICON: S3] S3 Remote State Bucket (Pre-created)              |  |  |
|  | [2] Merge -> main      |       | Secrets (4h STS + Static Config):      |    +--+->| nt548-lab2-tfstate-883920785893-us-east-1                    |  |  |
|  | [3] Manual Dispatch    |       |  AWS_ACCESS_KEY_ID / SECRET / TOKEN    |    |  |  |  - Versioning: ON | Encryption: AES256 | Public Block: ON    |  |  |
|  |  (plan/apply/destroy)  |       |  TF_STATE_BUCKET, MY_IP_CIDR, KEY_NAME |    |  |  |  - Key: nt548-lab2/terraform.tfstate + Native Lock (.tflock) |  |  |
|  +------------------------+       +----------------------------------------+    |  |  +--------------------------------------------------------------+  |  |
|                                                       |                         |  |    (State Read/Write & Lock via GitHub Runner, NOT VPC)            |  |
|                                                       v                         |  |                                                                    |  |
|  +-------------------------------------------------------------------------+    |  |  +--------------------------------------------------------------+  |  |
|  | [ICON: GitHub Actions] Terraform CI/CD (Checkov + Plan/Apply/Destroy)   |    |  |  | [ICON: VPC] Target AWS Infrastructure (Lab 01 + Hardening)   |  |  |
|  | Concurrency Group: terraform-aws-us-east-1                              |    |  |  |                                                              |  |  |
|  |                                                                         |    |  |  | VPC (10.0.0.0/16) | Default SG: 0 rules (CKV2_AWS_12)        |  |  |
|  |  +-------------------------------------------------------------------+  |    |  |  |  +------------------------+  +----------------------------+  |  |  |
|  |  | JOB 1: security-and-validate (Shift-Left Gate)                    |  |    |  |  |  | Public Subnet          |  | Private Subnet             |  |  |  |
|  |  |  1. Checkov Scan (.checkov.yml, soft_fail=false) -> SARIF         |  |    |  |  |  | 10.0.1.0/24(us-east-1a)|  | 10.0.2.0/24 (us-east-1a)   |  |  |  |
|  |  |  2. terraform fmt -check -recursive                               |  |    |  |  |  | map_public_ip=false    |  | map_public_ip=false        |  |  |  |
|  |  |  3. terraform init -backend=false && terraform validate           |  |    |  |  |  | (CKV_AWS_130)          |  |                            |  |  |  |
|  |  +-------------------------------------------------------------------+  |    |  |  |  | + IGW + Public RT      |  | + Private RT -> NAT GW     |  |  |  |
|  |                                    | (needs: pass)                      |    |  |  |  | + NAT GW + EIP         |  |                            |  |  |  |
|  |                                    v                                    |    |  |  |  | + Public EC2 (Bastion) |  | + Private EC2 (Internal)   |  |  |  |
|  |  +-------------------------------------------------------------------+  |    |  |  |  |   Pub SG: TCP 22 /32   |  |   Priv SG: TCP 22 (Pub SG) |  |  |  |
|  |  | JOB 2: terraform-deploy (AWS STS Credentials -> us-east-1)        |  |    |  |  |  |   IMDSv2 | EBS Enc     |  |   IMDSv2 | EBS Enc         |  |  |  |
|  |  |  1. Validate Secrets -> terraform init -backend-config (S3)       <--+----+  |  |  |   ebs_optimized=true   |  |   ebs_optimized=true       |  |  |  |
|  |  |  2. [1] PR / plan    : terraform plan                             |  |       |  |  |   PubIP (skip CKV88)   |  |   No PubIP (CKV_AWS_88 OK) |  |  |  |
|  |  |  3. [2] Push / apply : terraform apply -auto-approve && output    |--+-------+->|  +------------------------+  +----------------------------+  |  |  |
|  |  |  4. [3] Destroy      : terraform destroy -> SOP 5 Audit           |--+-------+->+--------------------------------------------------------------+  |  |
|  |  +-------------------------------------------------------------------+  |       |                                                                    |  |
|  +-------------------------------------------------------------------------+       +--------------------------------------------------------------------+  |
|                                                                                                                                                            |
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
```

### 2.2. Luồng Vận Hành & Ma Trận Checkov (Dùng Cho Giải Trình Báo Cáo)

- **Chế độ kích hoạt workflow (`.github/workflows/terraform.yml`):**
  - `pull_request` (nhánh `main`, thay đổi `terraform/**`) hoặc `workflow_dispatch` (`action = plan`): Checkov → `fmt` → `validate` → `terraform plan`.
  - `push` (merge vào `main`) hoặc `workflow_dispatch` (`action = apply`): Checkov → `fmt` → `validate` → `terraform apply -auto-approve`.
  - `workflow_dispatch` (`action = destroy`): Checkov → `fmt` → `validate` → `terraform destroy -auto-approve` → **AWS Cleanup Audit (`SOP 5`: 0 EC2 / 0 NAT GW / 0 EIP)**.
- **Ma trận kiểm soát Checkov (`terraform/.checkov.yml`):**

| Rule Checkov | Trạng Thái | Cách Xử Lý Trong `nt548-lab2` |
| :--- | :---: | :--- |
| `CKV2_AWS_12` (Default SG) | **Fix thật** | Khai báo `aws_default_security_group` đóng 0 ingress / 0 egress. |
| `CKV_AWS_79` (IMDSv2) | **Fix thật** | Đặt `http_tokens = "required"` cho cả Public EC2 và Private EC2. |
| `CKV_AWS_8` (EBS Encryption) | **Fix thật** | Đặt `encrypted = true` trên `root_block_device` (`gp3` 8GB). |
| `CKV_AWS_135` (EBS Optimized) | **Fix thật** | Bật `ebs_optimized = true` trên cả 2 EC2 (`t3.micro`, \$0 phát sinh). |
| `CKV_AWS_130` (Subnet Public IP) | **Fix thật** | Tắt `map_public_ip_on_launch = false` trên cả Public Subnet & Private Subnet. |
| `CKV_AWS_24` (SSH Ingress) | **Fix thật** | Giới hạn SSH `/32` (`var.my_ip_cidr`) cho Bastion và SG chaining cho Private EC2. |
| `CKV_AWS_88` (EC2 Public IP) | **Skip có chọn lọc** | Chỉ skip inline trên `aws_instance.public` (Bastion bắt buộc có Public IP); `aws_instance.private` vẫn bị kiểm tra chặt. |
| `CKV2_AWS_11`, `CKV_AWS_126`, `CKV2_AWS_41`, `CKV_AWS_382`, `CKV2_AWS_5` | **Skip có giải trình** | Do giới hạn Learner Lab (cấm tạo IAM Role/Profile mới, tránh phí CloudWatch Flow Logs/Detailed Monitoring), yêu cầu egress outbound test `curl`/`ping`, và cross-module false positive. |

---

## 3. Câu 2 (3 Điểm): Kiến Trúc Pipeline CloudFormation + CodeCommit + `cfn-lint` / `Taskcat`

### 3.1. Sơ Đồ Kiến Trúc (ASCII — Tỉ Lệ 16:9)

> **Quy ước luồng:** `[1]` Sync CodeCommit → `[2]` Lint + Taskcat (`us-east-1`) + Package S3 → `[3]` Deploy Nested Stacks / Destroy + Tham chiếu AWS Native (bị chặn trên Learner Lab).

```text
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                        NT548 LAB 02 — CAU 2: CLOUDFORMATION HYBRID CI/CD & TASKCAT / CFN-LINT (16:9)                                       |
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                                                                                                                            |
|  +------------------------+       +---------------------------------------------+  +--------------------------------------------------------------------+  |
|  | [ICON: User]           |       | [ICON: GitHub]                              |  | [ICON: AWS Cloud] Region: us-east-1 | Account: 883920785893        |  |
|  | Developer / Tech Lead  |       | Repo: nt548-lab2 (cloudformation/)          |  |                                                                    |  |
|  |                        |------>|  - main.yaml (Relative TemplateURLs)        |  |  +------------------------------+  +----------------------------+  |  |
|  | Push / PR / Dispatch   |       |  - templates/{vpc,sg,ec2}.yaml              |  |  | [ICON: CodeCommit]           |  | [ICON: S3]                 |  |  |
|  | (plan/apply/destroy)   |       |  - .taskcat.yml (Locked: us-east-1)         |  |  | Repo: nt548-lab2-cfn         |  | S3 Package Bucket          |  |  |
|  +------------------------+       |  - buildspec.yml (CodeBuild Parity)         |  |  | (Real AWS Repo via           |  | (CFN_PACKAGE_BUCKET)       |  |  |
|                                   +---------------------------------------------+  |  |  git-remote-codecommit)      |  | Packaged Nested Templates  |  |  |
|                                                          |                         |  +------------------------------+  +----------------------------+  |  |
|                                                          v                         |                ^                                  ^                |  |
|  +------------------------------------------------------------------------------+  |                | [1] Sync                         | [2c] Upload    |  |
|  | [ICON: GitHub Actions] Workflow: CloudFormation CI/CD (Hybrid Pipeline)      |  |                |                                  |                |  |
|  |                                                                              |  |                |                                  |                |  |
|  |  [1] Stage 1 — Source & Sync                                                 |--+----------------+                                  |                |  |
|  |      Checkout & push cloudformation/ -> AWS CodeCommit (nt548-lab2-cfn)      |  |                                                   |                |  |
|  |                                                                              |  |  +--------------------------------------------------------------+  |  |
|  |  [2] Stage 2 — Lint, Test & Package (Thay CodeBuild, dung buildspec.yml)     |  |  | [ICON: CloudFormation] AWS CloudFormation Service            |  |  |
|  |      2a. cfn-lint main.yaml templates/*.yaml                                 |  |  |                                                              |  |  |
|  |      2b. taskcat test run (us-east-1) -> tao & tu xoa stack tCaT-*           |--+--+-> (Ephemeral Test Stack: tCaT-nt548-lab2-*) -> Auto-Delete   |  |  |
|  |      2c. aws cloudformation package -> packaged-template.yaml                |--+--+----------------------------------------------+                  |  |
|  |                                                                              |  |  |                                                              |  |  |
|  |  [3] Stage 3 — Deploy & Cleanup                                              |  |  | [3] Root Stack: nt548-lab2-cfn-prod (CAPABILITY_AUTO_EXPAND) |  |  |
|  |      - Merge/Apply: aws cloudformation deploy (packaged-template.yaml)       |--+--+-> VpcStack  -->  SecurityGroupStack  -->  Ec2Stack           |  |  |
|  |      - Dispatch Destroy: delete-stack + SOP 5 Audit (0 tCaT-* / 0 NAT GW)    |  |  |     (VPC, Subnets, IGW, NAT+EIP, SGs, 2 EC2 IMDSv2/EBS Enc)  |  |  |
|  +------------------------------------------------------------------------------+  |  +--------------------------------------------------------------+  |  |
|                                                                                    +--------------------------------------------------------------------+  |
|  ................................................................................  ......................................................................  |
|  : [AWS NATIVE REFERENCE — BLOCKED ON LEARNER LAB (sop0-aws-permissions.txt)]   :  : AWS CodeBuild: AccessDeniedException (codebuild:ListProjects)      :  |
|  : CodeCommit -> [AWS CodeBuild (buildspec.yml)] -> [AWS CodePipeline (LabRole)]:  : AWS CodePipeline: LabRole omits codepipeline.amazonaws.com         :  |
|  ................................................................................  ......................................................................  |
|                                                                                                                                                            |
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
```

### 3.2. Thay Đổi Kiến Trúc CloudFormation Từ Lab 01 Sang Lab 02

| Điểm Thiết Kế | Lab 01 (`nt548-lab1`) | Lab 02 (`nt548-lab2`) | Lý Do Thay Đổi |
| :--- | :--- | :--- | :--- |
| **`TemplateURL` trong `main.yaml`** | Truyền tham số `TemplateBucketName` + `TemplatePrefix` và tự chạy `aws s3 sync`. | Khai báo đường dẫn tương đối (`templates/vpc.yaml`, `templates/security-groups.yaml`, `templates/ec2.yaml`). | Để lệnh `aws cloudformation package` tự động đóng gói/upload template con lên S3 (chống lỗi drift) và tương thích trực tiếp với **Taskcat**. |
| **Tên Security Group & Launch Template** | Cố định `${ProjectName}-cfn-...`. | Gắn `${AWS::StackName}` (hoặc để CloudFormation tự sinh). | Tránh lỗi xung đột trùng tên khi **Taskcat** tạo stack test ngẫu nhiên `tCaT-*` song song hoặc liên tiếp. |
| **Quản lý CodeBuild & CodePipeline** | Không có. | Lưu `buildspec.yml` chuẩn + chứng minh bằng chứng giới hạn IAM Learner Lab (`sop0-aws-permissions.txt`), thực thi Stage 2 & 3 qua GitHub Actions kết hợp AWS CodeCommit thật. | Đảm bảo chạy tự động end-to-end trên Learner Lab mà vẫn đạt đủ tiêu chí `CodeCommit`, `cfn-lint`, `Taskcat`, `package`, `deploy`. |

---

## 4. Câu 3 (4 Điểm): Kiến Trúc CI/CD Microservices GitOps (GitHub Actions + SonarQube Cloud + Argo CD + `kind`)

### 4.1. Sơ Đồ Kiến Trúc (ASCII — Tỉ Lệ 16:9)

> **Quy ước luồng:** `[1]` Push/PR GitHub → `[2]` GitHub Actions (`pytest-cov` + SonarQube Cloud Quality Gate) → `[3]` Build & Push Docker Hub + Bot commit tag `k8s/manifests.yaml` (`[skip ci]`) → `[4]` Argo CD GitOps Sync vào cụm `kind` (`~/.kube/lab02-config`).

```text
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                       NT548 LAB 02 — CAU 3: MICROSERVICES CI/CD GITOPS (GITHUB ACTIONS + SONARQUBE CLOUD + ARGO CD + KIND - 16:9)                          |
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
|                                                                                                                                                            |
|  +------------------------+       +----------------------------------------------------+       +--------------------------------------------------------+  |
|  | [ICON: User]           |       | [ICON: GitHub]  Repo: helios-ryuu/nt548-lab2       |       | [ICON: GitHub Actions] .github/workflows/microservices |  |
|  | Developer / Tech Lead  |------>|  - microservices/service-{a,b}/ (FastAPI, pytest)  |------>|  [1] Job 1: pytest-cov -> SonarQube Cloud (Gate Wait)  |  |
|  | Push code -> main      |       |  - microservices/k8s/manifests.yaml                |<------|  [2] Job 2: docker push -> github-actions[bot][skip ci]|  |
|  +------------------------+       +----------------------------------------------------+       +-------------------+------------------------------+-----+  |
|                                                             ^                                                      | [1] Scan                   | [2] Push |
|                                                             | [4] GitOps Poll / Auto-Sync                        v                              v          |
|                                                             |                                  +----------------------------+ +-----------------------+    |
|                                                             |                                  | [ICON: SonarQube Cloud]    | | [ICON: Docker Hub]    |    |
|                                                             |                                  | helios-ryuu_nt548-lab2     | | heliosryuu/           |    |
|                                                             |                                  | Passed | 100% Coverage     | | nt548-service-{a,b}   |    |
|                                                             |                                  | (Auto Analysis: OFF)       | | :3905c3a, :latest     |    |
|                                                             |                                  +----------------------------+ +-----------+-----------+    |
|  +----------------------------------------------------------|-----------------------------------------------------------------------------|-------------+  |
|  | FEDORA LOCAL HOST (Cost: $0 AWS | Podman 5.8.9 | sysctl fs.inotify.max_user_instances=8192)                                            | Pull (Always)  |
|  |                                                          |                                                                             v                |
|  |  +-------------------------------------------------------|-------------------------------------------------------------------------------------------+  |
|  |  | KUBERNETES: Lab 02 kind Cluster v1.37.0 (name: nt548-lab2 | kubeconfig: ~/.kube/lab02-config | extraPortMappings: 30080 -> localhost:30080)       |  |
|  |  |                                                       |                                                                                           |  |
|  |  |  +----------------------------------------------------+---------------+       +----------------------------------------------------------------+  |  |
|  |  |  | Namespace: argocd (Argo CD v3.6.6 GitOps Controller)               |       | Namespace: nt548-lab2 (microservices/k8s/manifests.yaml)       |  |  |
|  |  |  |                                                                    |       |                                                                |  |  |
|  |  |  |  +--------------------------------------------------------------+  |       |  +----------------------------------------------------------+  |  |  |
|  |  |  |  | [ICON: Argo CD] Application: nt548-lab2-microservices        |  |  [4]  |  | [ICON: K8s Svc] service-b (:8002, Pod 1/1 Running)       |  |  |  |
|  |  |  |  |  - Source: main -> microservices/k8s (prune + selfHeal)      |--+------>|  | NodePort 30080 (10.96.85.94) - /health, /api/summary     |  |  |  |
|  |  |  |  |  - UI port-forward 8443:443 -> Synced & Healthy              |  | Apply |  | Image: heliosryuu/nt548-service-b:3905c3a                |  |  |  |
|  |  |  |  +--------------------------------------------------------------+  |       |  +---------------------------+------------------------------+  |  |  |
|  |  |  +--------------------------------------------------------------------+       |                              | ClusterIP DNS (service-a:8001)  |  |  |
|  |  |                                                                               |                              v                                 |  |  |
|  |  |  +--------------------------------------------------------------------+       |  +----------------------------------------------------------+  |  |  |
|  |  |  | [GITOPS PULL MODEL] Security & Simplicity                          |       |  | [ICON: K8s Svc] service-a (:8001, Pod 1/1 Running)       |  |  |  |
|  |  |  |  - Argo CD chu dong keo YAML tu Git, khong can luu kubeconfig CI   |       |  | ClusterIP (10.96.185.255) - /health, /api/users          |  |  |  |
|  |  |  |  - Khong can mo port nguoc ve may local de trien khai K8s          |       |  | Image: heliosryuu/nt548-service-a:3905c3a                |  |  |  |
|  |  |  +--------------------------------------------------------------------+       |  +----------------------------------------------------------+  |  |  |
|  |  |                                                                               +----------------------------------------------------------------+  |  |
|  |  +---------------------------------------------------------------------------------------------------------------------------------------------------+  |
|  |                                                                                                                                                      |  |
|  |  =================================== STRICT KUBERNETES ISOLATION BOUNDARY (--kubeconfig ~/.kube/lab02-config) =====================================  |  |
|  |  | [LOCKED / UNTOUCHED] Existing 3-Node Kubernetes Cluster (~/.kube/config) - Tuyet doi KHONG bi ghi de boi Lab 02                                |  |  |
|  +------------------------------------------------------------------------------------------------------------------------------------------------------+  |
|                                                                                                                                                            |
+------------------------------------------------------------------------------------------------------------------------------------------------------------+
```

### 4.2. Các Thành Phần & Ràng Buộc An Toàn Câu 3

| Thành Phần | Cấu Hình Cốt Lõi | Vai Trò & Ràng Buộc An Toàn |
| :--- | :--- | :--- |
| **Microservices (`microservices/`)** | 2 Python FastAPI services (`service-a` cổng `8001`, `service-b` cổng `8002` gọi nội bộ `service-a` qua `/api/summary`), unit test `pytest-cov` + `Dockerfile` non-root (`UID 10001`). | Giữ pipeline gọn nhẹ, coverage cao và chứng minh giao tiếp liên dịch vụ trong Kubernetes. |
| **GitHub Actions (`.github/workflows/microservices.yml`)** | 2 jobs (`test-and-sonarqube` → `build-push-gitops`), tự động cập nhật tag trong `k8s/manifests.yaml` với `[skip ci]`. | Runner chạy trên GitHub Cloud (`ubuntu-latest`); `paths` loại trừ `microservices/k8s/**` để chống lặp CI vô hạn. |
| **SonarQube Cloud (`sonarcloud.io`)** | Tích hợp qua `SonarSource/sonarqube-scan-action@v5`, `sonar-project.properties` bật `sonar.qualitygate.wait=true`. | Quét code quality, bugs, coverage (`coverage.xml`) & chặn push Docker Hub nếu Quality Gate FAIL; tắt Automatic Analysis để không xung đột CI. |
| **Docker Hub (`docker.io`)** | Đẩy image `nt548-service-a` & `nt548-service-b` với tag `:<7-char-SHA>` và `:latest`. | Registry trung gian để cụm `kind` pull đúng phiên bản image vừa build (`imagePullPolicy: Always`). |
| **Argo CD & Cụm `kind` (`nt548-lab2`)** | `KIND_EXPERIMENTAL_PROVIDER=podman`, `infra-local/argocd-app.yaml` (`automated`, `prune`, `selfHeal`), `--kubeconfig ~/.kube/lab02-config`. | Deploy theo mô hình Pull GitOps (`Synced`/`Healthy`), cô lập 100% khỏi `~/.kube/config` gốc và truy cập qua `http://localhost:30080`. |

---

## 5. Hướng Dẫn Vẽ 3 Sơ Đồ Bằng Draw.io (Dành Cho TV4 & Tech Lead)

- **Chuẩn khung & xuất file:**
  - Chọn **16:9** (`1920 × 1080 px`, khổ ngang Landscape) cho cả 3 sơ đồ.
  - Xuất nguồn `.drawio` và ảnh PNG độ phân giải cao (`2x–4x`) vào `diagrams/`:
    - Câu 1: `diagrams/1-architecture.drawio` & `diagrams/1-architecture-4x.png`
    - Câu 2: `diagrams/2-architecture.drawio` & `diagrams/2-architecture-4x.png`
    - Câu 3: `diagrams/3-architecture.drawio` & `diagrams/3-architecture-4x.png`
- **Thư viện Icon trong Draw.io:** Bấm **More Shapes...** → bật **AWS 2024** (hoặc **AWS 2025**), **Kubernetes**, **General / Flowchart** (có thể chèn logo SVG chính thức cho GitHub Actions, Terraform, Checkov, SonarQube Cloud, Argo CD, Docker Hub, `kind`).
- **Bảng ánh xạ Shape & Màu sắc nhất quán cho cả 3 sơ đồ:**

| Thành Phần | Shape / Icon Khuyến Nghị | Quy Ước Màu Khung / Nền |
| :--- | :--- | :--- |
| **Khối Developer / GitHub** | `User` / `GitHub` icon | Xám đậm (`#333333`), nền trắng/xám nhạt |
| **Pipeline Runner (GitHub Actions)** | Khung chữ nhật bo góc, chia rõ các hộp Job/Stage nối mũi tên trái → phải | Viền xanh dương đậm (`#0066CC`), nền xanh rất nhạt |
| **Security & Quality Gates (`Checkov`, `cfn-lint`, `Taskcat`, `SonarQube Cloud`)** | Hình lục giác / khiên / hộp nổi bật đặt trên luồng pipeline | Viền cam/đỏ (`#D9534F` hoặc `#E67E22`), nền vàng/cam nhạt |
| **Khối AWS Cloud & Region (`us-east-1`)** | `AWS Cloud` + `Region` (nét đứt) | Viền đen/xám đậm & xanh dương nét đứt |
| **S3 State / Package Bucket** | `Amazon S3` icon | Icon xanh lá (`#3F8624`) |
| **AWS CodeCommit / CloudFormation** | `AWS CodeCommit` & `AWS CloudFormation` icons | Icon hồng/tím (`Developer Tools` / `Management`) |
| **AWS CodeBuild / CodePipeline (Tham chiếu bị chặn)** | Hộp nét đứt ghi rõ `Blocked on Learner Lab` | Viền xám/đỏ **nét đứt**, làm mờ nhẹ (`opacity: 75%`) để phân biệt với luồng chạy thật |
| **Target VPC (Câu 1 & 2)** | `VPC` icon thu gọn chứa 2 khung con `Public Subnet` & `Private Subnet` (gồm IGW, NAT+EIP, 2 EC2) | Giữ đúng hệ màu xanh lá (`Public`) / xanh dương (`Private`) như Lab 01 để đồng bộ hai bài báo cáo |
| **Fedora Host & Argo CD GitOps (Câu 3)** | Khung lớn ghi rõ `Fedora Host (kind provider=podman)` + icon `Argo CD` | Viền tím/xanh Fedora (`#51A2DA`) & cam Argo CD (`#EF7B4D`) |
| **Cụm `kind` & Microservices (Câu 3)** | `Kubernetes` icon + `Service` + `Pod` icons | Viền xanh dương Kubernetes (`#326CE5`), nền xanh nhạt |
| **Bức tường cách ly K8s (`~/.kube/config`)** | Đường kẻ đôi màu đỏ đậm + icon ổ khóa ở đáy sơ đồ Câu 3 | Viền đỏ đậm (`#C0392B`), nền xám cảnh báo |
