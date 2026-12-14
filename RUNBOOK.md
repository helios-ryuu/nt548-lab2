# Sổ Tay Thực Hành & Báo Cáo — NT548 Lab 02

Hướng dẫn từng bước để thực hành an toàn cả 3 câu của Lab 02, chụp đủ **24 ảnh minh chứng** và tổng hợp nội dung vào **Báo cáo Word**.

> **2 Nguyên tắc an toàn bắt buộc:**
> 1. **Bảo vệ ngân sách 50 USD trên AWS:** Làm **cuốn chiếu từng câu** (chạy xong Câu 1 → `destroy` sạch rồi mới làm Câu 2). Trước khi tắt phiên Learner Lab 4h, luôn kiểm tra lại bằng [Phần 5](#phần-5--kiểm-toán-tài-nguyên-aws-cuối-phiên-chống-hao-50-usd).
> 2. **Bảo vệ máy Fedora (Câu 3):** Cụm `kind` Lab 02 chỉ xuất kubeconfig ra **`~/.kube/lab02-config`** — **không chạm vào `~/.kube/config`** của cụm K8s 3-node sẵn có.

---

## Phần 0 — Chuẩn Bị Đầu Phiên AWS (Chung cho Câu 1 & Câu 2)

### 0.1. Bật Learner Lab & Kiểm tra quyền AWS
Sau khi nhấn **Start Lab**, copy credentials từ **AWS Details → AWS CLI: Show** vào `~/.aws/credentials` (region `us-east-1`), rồi kiểm tra nhanh:
```bash
aws sts get-caller-identity
aws iam get-role --role-name LabRole --query 'Role.AssumeRolePolicyDocument.Statement[].Principal.Service' --output text
aws codebuild list-projects --region us-east-1
aws codepipeline list-pipelines --region us-east-1
```
- **Tài khoản thực hành (`883920785893`):**
  - `CodeCommit` và `CloudFormation` **chạy được bình thường**.
  - `CodeBuild` bị `AccessDeniedException`, `iam:CreateRole` bị `AccessDenied`, và `LabRole` không cho `CodePipeline` thực hiện `AssumeRole` (`InvalidStructureException`) — đã lưu log đầy đủ tại `docs/evidence/q2/sop0-aws-permissions.txt`.
  - Do đó Câu 2 sử dụng mô hình **Hybrid**: lưu mã nguồn thật trên **AWS CodeCommit (`nt548-lab2-cfn`)**, giữ **`buildspec.yml` chuẩn**, và chạy bước test/deploy tự động bằng **GitHub Actions**.

> 📸 **CHỤP MINH CHỨNG (Câu 2):** Chụp màn hình terminal báo lỗi quyền `CodeBuild` / `CodePipeline` lưu tại **`docs/evidence/q2/q2-01-aws-iam-codebuild-limit.png`**.

### 0.2. Tạo 2 S3 Bucket & Xác nhận CodeCommit (chỉ làm 1 lần)
```bash
export AWS_REGION=us-east-1
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export TF_STATE_BUCKET="nt548-lab2-tfstate-${ACCOUNT_ID}-${AWS_REGION}"
export CFN_PACKAGE_BUCKET="nt548-lab2-cfn-pkg-${ACCOUNT_ID}-${AWS_REGION}"

# 1. Bucket lưu Terraform Remote State (Câu 1)
aws s3 mb "s3://${TF_STATE_BUCKET}" --region "${AWS_REGION}"
aws s3api put-bucket-versioning --bucket "${TF_STATE_BUCKET}" --versioning-configuration Status=Enabled
aws s3api put-public-access-block --bucket "${TF_STATE_BUCKET}" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

# 2. Bucket lưu Nested Templates cho `aws cloudformation package` (Câu 2)
aws s3 mb "s3://${CFN_PACKAGE_BUCKET}" --region "${AWS_REGION}"
aws s3api put-public-access-block --bucket "${CFN_PACKAGE_BUCKET}" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

# 3. Xác nhận/tạo repo AWS CodeCommit cho Câu 2
aws codecommit get-repository --repository-name nt548-lab2-cfn --region "${AWS_REGION}" >/dev/null 2>&1 || \
  aws codecommit create-repository --repository-name nt548-lab2-cfn \
    --repository-description "NT548 Lab 02 CloudFormation Nested Stacks" --region "${AWS_REGION}"
```

> 📸 **CHỤP MINH CHỨNG (Câu 1):** Chụp AWS S3 Console hiển thị bucket `nt548-lab2-tfstate-...` đã bật Versioning & Block Public Access lưu tại **`docs/evidence/q1/q1-01-s3-state.png`**.

### 0.3. Nạp GitHub Repository Secrets
Vào GitHub repo `nt548-lab2` → **Settings → Secrets and variables → Actions → Repository secrets → New repository secret** và nhập **7 Secrets**:

| Tên Secret | Giá Trị Nhập *(Account `883920785893`)* | Tần Suất & Cách Lấy |
| :--- | :--- | :--- |
| `AWS_ACCESS_KEY_ID` | *(Copy từ AWS Details)* | **Mỗi phiên 4h** — Learner Lab → **AWS Details → AWS CLI: Show** |
| `AWS_SECRET_ACCESS_KEY` | *(Copy từ AWS Details)* | **Mỗi phiên 4h** — Như trên |
| `AWS_SESSION_TOKEN` | *(Copy từ AWS Details)* | **Mỗi phiên 4h** — Như trên |
| `TF_STATE_BUCKET` | `nt548-lab2-tfstate-883920785893-us-east-1` | **1 lần** — Dùng cho Câu 1 |
| `CFN_PACKAGE_BUCKET` | `nt548-lab2-cfn-pkg-883920785893-us-east-1` | **1 lần** — Dùng cho Câu 2 |
| `MY_IP_CIDR` | `<IP_CUA_BAN>/32` *(VD: `113.161.x.x/32`)* | **1 lần** *(đổi Wi-Fi thì cập nhật)* — Bắt buộc có `/32` |
| `EC2_KEY_NAME` | `vockey` | **1 lần** — Key Pair mặc định của Learner Lab |

**Lệnh in nhanh 4 giá trị cố định để copy trực tiếp:**
```bash
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "TF_STATE_BUCKET    = nt548-lab2-tfstate-${ACCOUNT_ID}-us-east-1"
echo "CFN_PACKAGE_BUCKET = nt548-lab2-cfn-pkg-${ACCOUNT_ID}-us-east-1"
echo "MY_IP_CIDR         = $(curl -s https://checkip.amazonaws.com)/32"
echo "EC2_KEY_NAME       = $(aws ec2 describe-key-pairs --region us-east-1 --query 'KeyPairs[0].KeyName' --output text)"
```

> 📸 **CHỤP MINH CHỨNG (Câu 1):** Chụp màn hình danh sách Secrets trên GitHub lưu tại **`docs/evidence/q1/q1-02-gh-secrets.png`**.

---

## Phần 1 — Câu 1: Terraform + Checkov + GitHub Actions (3 Điểm)

### Bước 1 — Mở Pull Request để chạy Checkov & `terraform plan`
*(Không cần cài Checkov trên máy cá nhân; GitHub Actions tự chạy trong workflow).*
```bash
git checkout -b feat/q1-terraform-cicd
git add .github/workflows/terraform.yml terraform/ diagrams/1-architecture.drawio diagrams/1-architecture-4x.png docs/evidence/q1/ ARCHITECTURE.md RUNBOOK.md WBS.md
git status -s   # Đảm bảo CHƯA add cloudformation/ hay .github/workflows/cloudformation.yml
git commit -m "feat(q1): add Terraform modules, S3 backend, Checkov and GitHub Actions"
git push -u origin feat/q1-terraform-cicd
```
- Lên GitHub tạo **Pull Request** từ `feat/q1-terraform-cicd` → `main`.
- Đợi workflow **`Terraform CI/CD (Checkov + Plan/Apply/Destroy)`** chạy xanh (`Checkov Scan & Terraform Validate` → `Terraform Plan: 15 to add`).
- 📸 **CHỤP MINH CHỨNG (3 ảnh vì mỗi màn hình GitHub Actions chỉ xem được từng tab Summary / Job):**
  - Trang **Summary** hiển thị sơ đồ cả 2 job PR đều xanh → **`docs/evidence/q1/q1-03a-pr-summary.png`**
  - Log **Job 1** (`Checkov Scan` PASS + `terraform fmt/validate`) → **`docs/evidence/q1/q1-03b-checkov-pass.png`**
  - Log **Job 2** (`Terraform Plan`: `Plan: 15 to add, 0 to change, 0 to destroy`) → **`docs/evidence/q1/q1-03c-terraform-plan.png`**

### Bước 2 — Merge PR vào `main` để chạy `terraform apply`
- Nhấn **Merge pull request** trên GitHub → workflow tự động chạy `terraform apply -auto-approve` và in bảng Outputs.
- 📸 **CHỤP MINH CHỨNG (4 ảnh — 1 ảnh GitHub Actions + 3 ảnh trên AWS Console):**
  - Log GitHub Actions Apply xanh + Outputs → **`docs/evidence/q1/q1-04-gha-apply-green.png`**
  - AWS Console → **VPC → Your VPCs → `nt548-lab2-vpc` → tab `Resource map`** (hiện đủ VPC, 2 Subnets, 2 Route Tables, IGW, NAT GW) → **`docs/evidence/q1/q1-05a-vpc-resource-map.png`**
  - AWS Console → **EC2 → Instances** (2 máy `nt548-lab2-public-ec2` có Public IP & `nt548-lab2-private-ec2` không có Public IP đều `Running`) → **`docs/evidence/q1/q1-05b-ec2-instances.png`**
  - AWS Console → **S3 → `nt548-lab2-tfstate-883920785893-us-east-1` → `nt548-lab2/`** (thấy file `terraform.tfstate`) → **`docs/evidence/q1/q1-05c-s3-tfstate.png`**

### Bước 3 — Hủy hạ tầng ngay sau khi chụp ảnh (`destroy`)
- Vào tab **Actions** → chọn **`Terraform CI/CD (Checkov + Plan/Apply/Destroy)`** → bấm **Run workflow** (nhánh `main`) → chọn **`action = destroy`**.
- Workflow sẽ xóa toàn bộ 15 tài nguyên và tự chạy kiểm tra `[PASS] 0 EC2, 0 NAT GW, 0 EIP remaining`.
- 📸 **CHỤP MINH CHỨNG (2 ảnh):**
  - Hộp thoại **Run workflow** chọn `branch = main`, `action = destroy` → **`docs/evidence/q1/q1-06a-gha-dispatch-destroy.png`**
  - Log Destroy xanh + `[PASS] 0 EC2, 0 NAT GW, 0 EIP remaining` → **`docs/evidence/q1/q1-06b-gha-destroy-green.png`**
- Kéo `main` mới nhất về máy: `git checkout main && git pull origin main`.

### Nội dung cần đưa vào Báo cáo Word (Câu 1)
1. **Kiến trúc & Remote State:** Chèn sơ đồ [1-architecture-4x.png](./diagrams/1-architecture-4x.png); giải thích lý do dùng S3 Remote State (`use_lockfile = true`, khóa state trên S3 thay DynamoDB) để Runner GitHub Actions có thể `destroy` chính xác hạ tầng.
2. **Bảo mật Checkov (`.checkov.yml`):**
   - **6 rule fix thật trong code:** đóng Default SG (`CKV2_AWS_12`), IMDSv2 (`CKV_AWS_79`), mã hóa EBS (`CKV_AWS_8`), `ebs_optimized = true` (`CKV_AWS_135`), tắt tự cấp Public IP ở Public Subnet (`CKV_AWS_130`), giới hạn SSH `/32` (`CKV_AWS_24`); chỉ ngoại lệ inline `CKV_AWS_88` cho Bastion.
   - **5 rule skip có giải thích:** `CKV2_AWS_11` (Flow Logs cần IAM Role & phí CloudWatch), `CKV_AWS_126` (Detailed Monitoring tốn phí), `CKV2_AWS_41` (Learner Lab cấm tạo IAM Profile), `CKV_AWS_382` (cần egress outbound cho NAT/ProxyJump), `CKV2_AWS_5` (SG gắn chéo giữa 2 module).
3. **Minh chứng thực thi:** Chèn đủ 11 ảnh `q1-01` → `q1-06` (gồm `q1-03a/b/c`, `q1-05a/b/c`, `q1-06a/b`).

---

## Phần 2 — Câu 2: CloudFormation + CodeCommit + `cfn-lint` / `Taskcat` (3 Điểm)

### Bước 1 — Mở Pull Request để chạy `cfn-lint`, `package` & `Taskcat`
```bash
git checkout -b feat/q2-cfn-cicd
git add cloudformation/ .github/workflows/cloudformation.yml diagrams/2-architecture.drawio diagrams/2-architecture-4x.png docs/evidence/q2/
git commit -m "feat(q2): add CloudFormation nested stacks, Taskcat, buildspec and CI/CD workflow"
git push -u origin feat/q2-cfn-cicd
```
- Lên GitHub tạo **Pull Request** từ `feat/q2-cfn-cicd` → `main`.
- Workflow **`CloudFormation CI/CD (Hybrid Pipeline)`** sẽ chạy `cfn-lint` → `aws cloudformation package` (upload template con lên S3) → **`taskcat test run`** (khóa cứng `us-east-1`, tạo thử stack `tCaT-*` rồi tự xóa; có bước dự phòng tự xóa nếu `tCaT-*` bị treo).
- 📸 **CHỤP MINH CHỨNG:** Lưu log GitHub Actions chạy xanh `cfn-lint` + `package` + `taskcat` tại **`docs/evidence/q2/q2-02-pr-cfnlint-taskcat-package.png`**.

### Bước 2 — Merge PR vào `main` để đồng bộ CodeCommit & Deploy Nested Stacks
- Nhấn **Merge pull request** → workflow tự động đẩy mã nguồn lên **AWS CodeCommit (`nt548-lab2-cfn`)**, đóng gói lại và chạy `aws cloudformation deploy` tạo Root Stack `nt548-lab2-cfn-prod` (`VpcStack`, `SecurityGroupStack`, `Ec2Stack`).
- 📸 **CHỤP MINH CHỨNG (3 ảnh — 1 ảnh GitHub Actions + 2 ảnh trên AWS Console):**
  - Log GitHub Actions Deploy xanh + bảng Outputs (`Successfully created/updated stack - nt548-lab2-cfn-prod`) → **`docs/evidence/q2/q2-03-gha-cfn-deploy-green.png`**
  - AWS CodeCommit Console hiển thị repo `nt548-lab2-cfn` đã có code → **`docs/evidence/q2/q2-04a-codecommit-repo.png`**
  - AWS CloudFormation Console hiển thị Root Stack + 3 Nested Stacks `CREATE_COMPLETE` → **`docs/evidence/q2/q2-04b-cfn-nested-deployed.png`**

### Bước 3 — Hủy Stack & Kiểm toán cuối phiên (`destroy`)
- Vào tab **Actions** → chọn **`CloudFormation CI/CD (Hybrid Pipeline)`** → **Run workflow** (nhánh `main`) → chọn **`action = destroy`**, **không tick** ô `Also run Taskcat when action=apply` *(để mặc định bỏ chọn; tùy chọn này chỉ có tác dụng khi chạy `action = apply`)* → bấm **Run workflow**.
- Workflow xóa stack `nt548-lab2-cfn-prod`, dọn sạch mọi `tCaT-*` (nếu có) và chạy kiểm toán **SOP 5**.
- 📸 **CHỤP MINH CHỨNG:** Lưu log Destroy + Cleanup Audit xanh tại **`docs/evidence/q2/q2-05-cleanup.png`**.
- Kéo `main` mới nhất về máy (`git checkout main && git pull origin main`) và chạy lại [Phần 5](#phần-5--kiểm-toán-tài-nguyên-aws-cuối-phiên-chống-hao-50-usd) trước khi kết thúc phiên AWS.

### Nội dung cần đưa vào Báo cáo Word (Câu 2)
1. **Kiến trúc & Nâng cấp từ Lab 01:** Chèn sơ đồ [2-architecture-4x.png](./diagrams/2-architecture-4x.png); giải thích việc chuyển `TemplateURL` sang đường dẫn tương đối (`templates/*.yaml`) để dùng `aws cloudformation package` và bỏ `GroupName` / `LaunchTemplateName` cố định để tránh trùng tên khi Taskcat chạy test.
2. **Giải trình giới hạn Learner Lab (mục Khó khăn & Giải pháp):** Đưa ảnh `q2-01-aws-iam-codebuild-limit.png` + log `docs/evidence/q2/sop0-aws-permissions.txt` chứng minh CodeBuild & CodePipeline bị chặn quyền IAM, kèm thiết kế chuẩn `cloudformation/buildspec.yml` và mô hình Hybrid dùng CodeCommit thật + GitHub Actions.
3. **Minh chứng thực thi:** Chèn đủ 6 ảnh `q2-01` → `q2-05` (gồm `q2-04a/b`).

---

## Phần 3 — Câu 3: Microservices CI/CD GitOps với GitHub Actions, SonarQube Cloud & Argo CD (4 Điểm — \$0 AWS)

### 3.1. Cài `kind`, chỉnh inotify & tạo cụm Kubernetes cách ly (`~/.kube/lab02-config`)
- Hiện trạng trên máy đã có sẵn: `podman 5.8.9`, `kubectl v1.37.0`, `~/.kube/config` gốc an toàn.
- Cài `kind v0.33.0` vào `~/.local/bin/kind`, nâng giới hạn `inotify` *(tránh lỗi `kube-proxy`: `fsnotify watcher init: too many open files` trên Fedora)* rồi khởi tạo cụm cách ly:
```bash
curl -Lo ~/.local/bin/kind https://kind.sigs.k8s.io/dl/v0.33.0/kind-linux-amd64
chmod +x ~/.local/bin/kind

sudo sysctl -w fs.inotify.max_user_instances=8192
sudo sysctl -w fs.inotify.max_user_watches=1048576

ls -l ~/.kube/config
KIND_EXPERIMENTAL_PROVIDER=podman kind create cluster \
  --name nt548-lab2 \
  --config /home/helios/main/projects/nt548-lab2/infra-local/kind-config.yaml \
  --kubeconfig ~/.kube/lab02-config

ls -l ~/.kube/config
kubectl --kubeconfig ~/.kube/lab02-config get nodes
```

### 3.2. Cài Argo CD trên cụm `kind` & mở cổng UI
```bash
kubectl --kubeconfig ~/.kube/lab02-config create namespace argocd
kubectl --kubeconfig ~/.kube/lab02-config apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml

kubectl --kubeconfig ~/.kube/lab02-config wait --for=condition=Ready pods --all -n argocd --timeout=180s

# Lấy mật khẩu đăng nhập Argo CD UI (user: admin)
kubectl --kubeconfig ~/.kube/lab02-config -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```
- Mở cổng Argo CD UI ở một tab terminal khác (`https://localhost:8443`, user `admin`):
```bash
kubectl --kubeconfig ~/.kube/lab02-config port-forward svc/argocd-server -n argocd 8443:443
```
- 📸 **CHỤP MINH CHỨNG:** Lưu terminal `get nodes` (`Ready`), `get pods -n argocd`, & `ls -l ~/.kube/config` không đổi tại **`docs/evidence/q3/q3-01-kind-argocd-ready.png`**.

### 3.3. Cấu hình SonarQube Cloud, Docker Hub Token, 3 GitHub Secrets & Push lên `main`
1. **SonarQube Cloud (`https://sonarcloud.io`):**
   - Đăng nhập bằng tài khoản GitHub → **Analyze new project** → chọn repo **`helios-ryuu/nt548-lab2`**.
   - Vào Project Settings → **Administration → Analysis Method** → **tắt Automatic Analysis** *(vì repo dùng CI-based analysis trong GitHub Actions)*.
   - Vào **My Account → Security → Generate Tokens** → tạo token dùng cho `SONAR_TOKEN`.
2. **Docker Hub Personal Access Token:**
   - Mở `https://app.docker.com/settings/personal-access-tokens` *(hoặc Avatar → Account settings → Personal access tokens)* → **Generate new token** → chọn quyền **`Read & Write`** → copy token `dckr_pat_...`.
3. **Thêm đủ 3 Secrets trên GitHub** (`Settings → Secrets and variables → Actions`):
   - `SONAR_TOKEN`: Token từ SonarQube Cloud *(khớp `sonar.organization=helios-ryuu` & `sonar.projectKey=helios-ryuu_nt548-lab2` trong `microservices/sonar-project.properties`)*.
   - `DOCKERHUB_USERNAME`: Docker Hub username *(viết thường, ví dụ `heliosryuu` — không dùng email)*.
   - `DOCKERHUB_TOKEN`: Docker Hub Access Token vừa tạo ở bước trên.
4. **Commit & Push mã nguồn Câu 3 lên nhánh `main`** *(làm sau khi đã có đủ 3 Secrets để lần chạy đầu của GitHub Actions xanh ngay; tránh dùng `git add .` khi còn file `.bkp` hoặc ảnh chưa chốt)*:
```bash
cd /home/helios/main/projects/nt548-lab2
git add .gitignore README.md RUNBOOK.md ARCHITECTURE.md WBS.md \
  .github/workflows/microservices.yml infra-local/ microservices/ docs/evidence/q3/.gitkeep
git commit -m "feat(q3): add microservices GitOps CI/CD with GitHub Actions, SonarQube Cloud and Argo CD"
git push origin main
```

### 3.4. Chạy Pipeline GitHub Actions & Kiểm chứng Argo CD tự đồng bộ
1. Mở tab **Actions** trên GitHub theo dõi workflow **`Microservices CI/CD (SonarQube Cloud + GitOps)`** tự chạy sau khi push ở Bước 3.3 *(hoặc kích hoạt thủ công bằng **Run workflow**)*:
   - **Job 1 (`Unit Test & SonarQube Cloud`):** chạy `pytest` (`coverage.xml`) → quét **SonarQube Cloud** (`sonar.qualitygate.wait=true`).
   - **Job 2 (`Build, Push Docker Hub & Update GitOps Tag`):** build & push image lên Docker Hub → bot tự cập nhật tag mới trong `microservices/k8s/manifests.yaml` (`[skip ci]`).
2. Áp dụng Argo CD Application *(nếu chưa apply)* hoặc bấm **REFRESH** trên Argo CD UI (`https://localhost:8443`) để thấy `nt548-lab2-microservices` chuyển **`Synced` / `Healthy`**, rồi kiểm tra endpoint thực tế:
```bash
kubectl --kubeconfig ~/.kube/lab02-config apply -f /home/helios/main/projects/nt548-lab2/infra-local/argocd-app.yaml
kubectl --kubeconfig ~/.kube/lab02-config get pods,svc -n nt548-lab2 -o wide
curl -s http://localhost:30080/health
curl -s http://localhost:30080/api/summary

# Kéo commit cập nhật tag [skip ci] của bot về máy trước khi commit ảnh minh chứng
git pull --rebase --autostash origin main
```
- 📸 **CHỤP MINH CHỨNG (6 ảnh):**
  - GitHub Actions workflow **`Microservices CI/CD (SonarQube Cloud + GitOps)`** xanh cả 2 job → **`docs/evidence/q3/q3-02-gha-ci-green.png`**
  - SonarQube Cloud Dashboard **Quality Gate: Passed** → **`docs/evidence/q3/q3-03-sonarqube-quality-gate.png`**
  - Docker Hub hiển thị tag image `nt548-service-a` / `nt548-service-b` đã push → **`docs/evidence/q3/q3-04-dockerhub-images.png`**
  - Argo CD UI hiển thị Application `nt548-lab2-microservices` trạng thái **Synced / Healthy** → **`docs/evidence/q3/q3-05-argocd-synced.png`**
  - `kubectl --kubeconfig ~/.kube/lab02-config get pods,svc -n nt548-lab2` (`Running`) → **`docs/evidence/q3/q3-06-app-resources.png`**
  - Kiểm thử `curl` `/health` & `/api/summary` qua NodePort `30080` → **`docs/evidence/q3/q3-07-curl-ok.png`**

### 3.5. Dọn dẹp môi trường Local sau khi demo xong
```bash
KIND_EXPERIMENTAL_PROVIDER=podman kind delete cluster --name nt548-lab2 --kubeconfig ~/.kube/lab02-config
rm -f ~/.kube/lab02-config
```

### Nội dung cần đưa vào Báo cáo Word (Câu 3)
1. **Kiến trúc GitOps & Cách ly môi trường:** Giải thích mô hình tách CI (**GitHub Actions + SonarQube Cloud + Docker Hub**) khỏi CD (**Argo CD GitOps** trên cụm `kind`), kiến trúc 2 microservices (`service-a`, `service-b` giao tiếp qua ClusterIP DNS + NodePort `30080`), và cách cô lập `--kubeconfig ~/.kube/lab02-config` khỏi cụm 3-node sẵn có.
2. **Chất lượng mã nguồn (CI/CD):** Unit test + coverage (`pytest-cov`) và SonarQube Cloud Quality Gate (`sonar.qualitygate.wait=true`).
3. **Minh chứng thực thi:** Chèn đủ 7 ảnh `q3-01` → `q3-07`.

---

## Phần 4 — Phối Hợp Nhóm & Checklist 24 Ảnh Minh Chứng

### 4.1. Checklist ảnh minh chứng (`docs/evidence/`)
- **Câu 1 (`docs/evidence/q1/` — 11 ảnh):** `q1-01-s3-state.png`, `q1-02-gh-secrets.png`, `q1-03a-pr-summary.png`, `q1-03b-checkov-pass.png`, `q1-03c-terraform-plan.png`, `q1-04-gha-apply-green.png`, `q1-05a-vpc-resource-map.png`, `q1-05b-ec2-instances.png`, `q1-05c-s3-tfstate.png`, `q1-06a-gha-dispatch-destroy.png`, `q1-06b-gha-destroy-green.png`
- **Câu 2 (`docs/evidence/q2/` — 6 ảnh + 1 log):** `q2-01-aws-iam-codebuild-limit.png` *(kèm `sop0-aws-permissions.txt`)*, `q2-02-pr-cfnlint-taskcat-package.png`, `q2-03-gha-cfn-deploy-green.png`, `q2-04a-codecommit-repo.png`, `q2-04b-cfn-nested-deployed.png`, `q2-05-cleanup.png`
- **Câu 3 (`docs/evidence/q3/` — 7 ảnh):** `q3-01-kind-argocd-ready.png`, `q3-02-gha-ci-green.png`, `q3-03-sonarqube-quality-gate.png`, `q3-04-dockerhub-images.png`, `q3-05-argocd-synced.png`, `q3-06-app-resources.png`, `q3-07-curl-ok.png`

### 4.2. Phân chia thư mục cho 4 thành viên (tránh xung đột Git)
- **TV1 — Ngô Tiến Sỹ (`23521367`, Tech Lead):** `.github/`, `terraform/`, `cloudformation/`, `infra-local/`, `microservices/k8s/`
- **TV2 — Trần Hồng Phúc (`23521222`, App Dev & Test Support):** `microservices/service-*` (code, unit test, `Dockerfile`) & `docs/evidence/test-logs/`
- **TV3 — Điền Quốc Huy (`23520600`, QA & Evidence):** `docs/evidence/`
- **TV4 — Đặng Thế Long (`22520804`, Diagrams, Report & Docs):** `diagrams/`, `docs/report/`, cập nhật `WBS.md`

### 4.3. Cheatsheet Git 5 lệnh (cho Phúc, Huy, Long)
```bash
git pull --rebase origin main
git status
git add <thu-muc-cua-ban>/
git commit -m "docs(q3): add screenshots"
git push origin main
```

---

## Phần 5 — Kiểm Toán Tài Nguyên AWS Cuối Phiên (Chống Hao 50 USD)

Chạy cuối mỗi phiên làm Câu 1 hoặc Câu 2 — đặc biệt bắt buộc sau khi chạy **Taskcat**:
```bash
echo "=== 1. EC2 ==="
aws ec2 describe-instances --filters "Name=instance-state-name,Values=pending,running,stopping,stopped" \
  --query 'Reservations[].Instances[].{ID:InstanceId,State:State.Name}' --output table

echo "=== 2. NAT Gateways (NGỐN TIỀN NGẦM!) ==="
aws ec2 describe-nat-gateways --filter "Name=state,Values=pending,available" \
  --query 'NatGateways[].{ID:NatGatewayId,State:State}' --output table

echo "=== 3. Elastic IPs mồ côi ==="
aws ec2 describe-addresses --query 'Addresses[].{AllocId:AllocationId,IP:PublicIp,Assoc:AssociationId}' --output table

echo "=== 4. CloudFormation Stacks (gồm cả tCaT-* của Taskcat!) ==="
aws cloudformation list-stacks \
  --stack-status-filter CREATE_COMPLETE UPDATE_COMPLETE ROLLBACK_COMPLETE CREATE_IN_PROGRESS DELETE_FAILED \
  --query 'StackSummaries[].{Name:StackName,Status:StackStatus}' --output table
```
