# NT548 — Bài Tập Thực Hành 02: Tự Động Hóa Hạ Tầng AWS & CI/CD Microservices (DevSecOps)

> **Môn học:** Công nghệ DevOps và Ứng dụng (`NT548`)  
> **Khoa:** Mạng máy tính và Truyền thông — Trường Đại học Công nghệ Thông tin (UIT - ĐHQG-HCM)  
> **Giảng viên hướng dẫn:** ThS. Lê Anh Tuấn  
> **Hạ tầng thực hành:** AWS Academy Learner Lab (`us-east-1`, 50 USD) cho Câu 1 & Câu 2 | GitHub Actions + SonarQube Cloud + Argo CD trên Fedora Local (`kind`, \$0 AWS) cho Câu 3

---

## 1. Thông Tin Nhóm Thực Hiện (4 Thành Viên)

| STT | MSSV | Họ và Tên | Vai Trò | Phụ Trách Chính |
| :-: | :---: | :--- | :--- | :--- |
| 1 | `23521367` | **Ngô Tiến Sỹ** | **Tech Lead** | GitHub Actions + Checkov (Câu 1), CodeCommit/CodeBuild/CodePipeline (Câu 2), GitHub Actions + SonarQube Cloud + Argo CD/`kind` (Câu 3) |
| 2 | `23521222` | **Trần Hồng Phúc** | **App Dev & Test Support** | Phát triển app microservices mẫu (2–3 service nhẹ Python/Node.js + `/health` + unit test + `Dockerfile` non-root), hỗ trợ kiểm thử theo `RUNBOOK.md` |
| 3 | `23520600` | **Điền Quốc Huy** | **QA & Evidence** | Kiểm thử hoạt động 3 pipeline CI/CD & dịch vụ trên `kind`, chụp & chuẩn hóa toàn bộ ảnh minh chứng vào `docs/evidence/` |
| 4 | `22520804` | **Đặng Thế Long** | **Diagrams, Report & Docs** | Vẽ sơ đồ 3 pipeline CI/CD (Draw.io), chủ trì Báo cáo Word Lab 02 (3 câu), rà soát `README.md` và cập nhật `WBS.md` |

---

## 2. Phạm Vi & Thang Điểm Đề Bài

| Câu | Nội Dung Cốt Lõi | Công Cụ Chính | Điểm |
| :-: | :--- | :--- | :-: |
| **Câu 1** | Kế thừa hạ tầng Terraform từ Lab 01, tự động hóa CI/CD & quét tuân thủ bảo mật | Terraform (S3 Remote State), GitHub Actions, **Checkov** | **3.0** |
| **Câu 2** | Kế thừa hạ tầng CloudFormation từ Lab 01, tự động hóa kiểm tra & triển khai trên AWS | AWS CodeCommit, AWS CodeBuild (**cfn-lint**, **Taskcat**, `package`), AWS CodePipeline | **3.0** |
| **Câu 3** | Xây dựng pipeline CI/CD cho ứng dụng microservices (test, quét chất lượng, build, push, deploy GitOps) | **GitHub Actions**, **SonarQube Cloud**, **Docker Hub**, **Argo CD**, **`kind` (`~/.kube/lab02-config`)** | **4.0** |

---

## 3. Kiến Trúc Tổng Thể 3 Pipeline

```mermaid
flowchart LR
    subgraph Q1["Câu 1 (3đ): Terraform CI/CD + DevSecOps"]
        GH1["GitHub Repo\n(terraform/)"] --> GHA["GitHub Actions"]
        GHA --> CKV["Checkov Scan\n(.checkov.yml)"]
        CKV --> TF["Terraform Plan/Apply\n(S3 Remote State)"]
        TF --> AWS1["AWS VPC + EC2\n(us-east-1)"]
    end

    subgraph Q2["Câu 2 (3đ): CloudFormation CI/CD (AWS Native)"]
        CC["AWS CodeCommit\n(git-remote-codecommit)"] --> CP["AWS CodePipeline\n(LabRole)"]
        CP --> CB["AWS CodeBuild\ncfn-lint -> Taskcat (us-east-1)\n-> cloudformation package"]
        CB --> CFN["CloudFormation Deploy\n(Nested Stacks via S3)"]
    end

    subgraph Q3["Câu 3 (4đ): Microservices CI/CD GitOps ($0 AWS)"]
        GH3["GitHub Repo\n(microservices/)"] --> GHA3["GitHub Actions\n(pytest-cov + Build/Push)"]
        GHA3 --> SQ["SonarQube Cloud\n(Quality Gate)"]
        SQ --> DH["Docker Hub\n(Push Images)"]
        DH --> GITOPS["Update Tag\n(k8s/manifests.yaml)"]
        GITOPS --> ARGO["Argo CD GitOps\n(kind ~/.kube/lab02-config)"]
    end
```

### Các Nguyên Tắc Kỹ Thuật Bắt Buộc
1. **Câu 1 — Bắt buộc S3 Remote State:** GitHub Runner bị xóa sau mỗi lần chạy; dùng S3 backend (`use_lockfile = true`, không cần DynamoDB) để đảm bảo luôn chạy được `terraform destroy` tự động, không bỏ sót NAT Gateway gây cạn 50 USD.
2. **Câu 2 — `git-remote-codecommit` + `package` + Taskcat `us-east-1`:** Learner Lab không cho tạo IAM User (nên không có Git HTTPS credentials tĩnh) → đẩy code lên CodeCommit qua `git-remote-codecommit`. CodeBuild chạy `cfn-lint` → `taskcat` (chỉ 1 region `us-east-1`) → `aws cloudformation package` để CodePipeline triển khai được Nested Stacks bằng `LabRole`. Nếu Learner Lab chặn quyền CodeCommit/CodePipeline, chuyển sang phương án dự phòng GitHub/S3 Source và ghi rõ bằng chứng trong báo cáo.
3. **Câu 3 — Cách ly tuyệt đối Kubernetes & GitOps với Argo CD:**
   - Pipeline CI chạy trên **GitHub Actions** (`pytest` + `SonarQube Cloud` Quality Gate + build/push **Docker Hub**) rồi cập nhật tag image trong `microservices/k8s/manifests.yaml` (`[skip ci]`).
   - Cụm Kubernetes dùng **`kind`** (`KIND_EXPERIMENTAL_PROVIDER=podman`) cài **Argo CD** tự động đồng bộ từ GitHub và xuất kubeconfig riêng ra **`~/.kube/lab02-config`** — **tuyệt đối không chạm vào `~/.kube/config` mặc định** của cụm 3-node sẵn có.

---

## 4. Cấu Trúc Thư Mục

```text
nt548-lab2/
├── README.md                            # Tài liệu tổng quan & hướng dẫn chấm bài
├── ARCHITECTURE.md                      # Thiết kế chi tiết 3 pipeline & sơ đồ 16:9
├── RUNBOOK.md                           # Sổ tay vận hành chi tiết 3 câu (SOP) & Git cheatsheet
├── WBS.md                               # Phân rã công việc & lịch trình 21/11/2026 - 10/12/2026
├── .gitignore                           # Chặn state, secrets, taskcat_outputs, lab02-config, build cache
├── .github/
│   └── workflows/
│       ├── terraform.yml                # Câu 1: Checkov + Terraform Plan/Apply + Manual Destroy
│       ├── cloudformation.yml           # Câu 2: CodeCommit Sync + cfn-lint + Taskcat + Deploy/Destroy
│       └── microservices.yml            # Câu 3: pytest + SonarQube Cloud + Docker Hub + GitOps Tag
├── terraform/                           # Câu 1: Kế thừa Lab 01 + S3 backend + Hardening + .checkov.yml
│   ├── backend.tf
│   ├── main.tf
│   ├── variables.tf
│   ├── outputs.tf
│   ├── .checkov.yml
│   └── modules/
├── cloudformation/                      # Câu 2: Kế thừa Lab 01 + CodeBuild + Taskcat
│   ├── main.yaml
│   ├── templates/
│   ├── buildspec.yml                    # cfn-lint -> taskcat -> aws cloudformation package
│   └── .taskcat.yml                     # Khóa region: us-east-1
├── microservices/                       # Câu 3: 2 FastAPI microservices + GitOps manifests
│   ├── sonar-project.properties         # Cấu hình quét SonarQube Cloud + coverage.xml
│   ├── service-a/                       # User Service (code, unit test, Dockerfile)
│   ├── service-b/                       # Order Service + /api/summary (code, unit test, Dockerfile)
│   └── k8s/
│       └── manifests.yaml               # Kubernetes Namespace, Deployments, Services (NodePort 30080)
├── infra-local/                         # Câu 3: Hạ tầng kind + Argo CD trên Fedora
│   ├── kind-config.yaml                 # Cấu hình cụm kind chạy trên Podman (mở NodePort 30080)
│   └── argocd-app.yaml                  # Khai báo Argo CD Application (GitOps automated sync)
├── diagrams/                            # Sơ đồ 3 pipeline CI/CD (.drawio & PNG 4x)
│   ├── 1-architecture.{drawio,png}
│   ├── 2-architecture.{drawio,png}
│   └── 3-architecture.{drawio,png}
└── docs/
    ├── evidence/                        # 24 ảnh minh chứng & log kiểm toán theo q1/, q2/, q3/
    └── report/                          # Bản thảo & file Báo cáo Word hoàn chỉnh
```

---

## 5. Yêu Cầu Môi Trường

### Chung (Câu 1 & Câu 2 — AWS Academy Learner Lab)
- **AWS CLI v2** (`>= 2.15`), cấu hình `region = us-east-1`.
- **Terraform** (`>= 1.10`) & **Checkov** (`pip install --user checkov`).
- **CloudFormation tools:** `cfn-lint`, `taskcat`, `git-remote-codecommit` (`pip install --user cfn-lint taskcat git-remote-codecommit`).
- **GitHub Repository Secrets** (cập nhật mỗi phiên 4h): `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `TF_STATE_BUCKET`, `CFN_PACKAGE_BUCKET`, `MY_IP_CIDR`, `EC2_KEY_NAME`.

### Riêng Câu 3 (GitHub Actions + SonarQube Cloud + Argo CD trên `kind`)
- **Podman** & **kind** (`>= 0.24`) chạy với `KIND_EXPERIMENTAL_PROVIDER=podman` (trên Fedora desktop nâng `fs.inotify.max_user_instances=8192` để `kube-proxy` chạy ổn định).
- **kubectl** (luôn chỉ định `--kubeconfig ~/.kube/lab02-config`).
- Tài khoản **SonarQube Cloud** (`SONAR_TOKEN`, tắt Automatic Analysis để dùng CI-based analysis) và **Docker Hub** (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`).

---

## 6. Hướng Dẫn Chạy & Kiểm Tra Kết Quả Theo Từng Câu

> Xem từng bước chi tiết, lệnh mẫu và cách xử lý sự cố tại [RUNBOOK.md](./RUNBOOK.md).

### 6.1. Câu 1 — Terraform + GitHub Actions + Checkov (3 điểm)
1. Tạo S3 bucket lưu Remote State (`nt548-lab2-tfstate-<account-id>-us-east-1`).
2. Cập nhật 3 khóa STS tạm thời từ Learner Lab vào **GitHub Actions Secrets**.
3. Push code (hoặc mở Pull Request) → GitHub Actions chạy **Checkov** + `terraform plan`.
4. Merge vào `main` → tự động chạy `terraform apply -auto-approve`.
5. Xác minh hạ tầng trên AWS Console/CLI, chụp ảnh minh chứng, sau đó chạy ngay workflow **`workflow_dispatch` → `action=destroy`** để xóa sạch tài nguyên.

### 6.2. Câu 2 — CloudFormation + CodeCommit + `cfn-lint` / `Taskcat` (3 điểm)
1. Chuẩn bị S3 package bucket (`nt548-lab2-cfn-<account-id>-us-east-1`), repo CodeCommit `nt548-lab2-cfn` và cấu hình `CFN_PACKAGE_BUCKET` trong GitHub Secrets.
2. Lưu `cloudformation/buildspec.yml` chuẩn AWS CodeBuild (`cfn-lint` → `taskcat` → `aws cloudformation package`) cùng bằng chứng giới hạn quyền IAM Learner Lab (`docs/evidence/q2/sop0-aws-permissions.txt`).
3. Workflow `.github/workflows/cloudformation.yml` tự đồng bộ code sang AWS CodeCommit qua `git-remote-codecommit`, chạy `cfn-lint` + `taskcat` (`us-east-1`) + `aws cloudformation package` + `aws cloudformation deploy` tạo Nested Stacks (`CREATE_COMPLETE`).
4. Kiểm tra tài nguyên trên AWS Console, chụp minh chứng rồi chạy `workflow_dispatch` (`action=destroy`) kèm kiểm toán dọn sạch stack `tCaT-*` mồ côi.

### 6.3. Câu 3 — GitHub Actions + SonarQube Cloud + Argo CD + `kind` (4 điểm)
1. Tăng giới hạn `inotify`, tạo cụm `kind` **cách ly hoàn toàn** và cài **Argo CD**:
   ```bash
   sudo sysctl -w fs.inotify.max_user_instances=8192
   sudo sysctl -w fs.inotify.max_user_watches=1048576
   KIND_EXPERIMENTAL_PROVIDER=podman kind create cluster \
     --name nt548-lab2 \
     --config infra-local/kind-config.yaml \
     --kubeconfig ~/.kube/lab02-config
   kubectl --kubeconfig ~/.kube/lab02-config create namespace argocd
   kubectl --kubeconfig ~/.kube/lab02-config apply -n argocd --server-side --force-conflicts \
     -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
   kubectl --kubeconfig ~/.kube/lab02-config wait --for=condition=Ready pods --all -n argocd --timeout=180s
   ```
2. Cấu hình 3 GitHub Secrets (`SONAR_TOKEN`, `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`), push code lên `main` để `.github/workflows/microservices.yml` chạy (`pytest` → `SonarQube Cloud` Quality Gate → build/push `Docker Hub` → cập nhật tag `microservices/k8s/manifests.yaml`).
3. Khai báo Argo CD Application, xác nhận trạng thái `Synced` / `Healthy` và kiểm tra ứng dụng + endpoint:
   ```bash
   kubectl --kubeconfig ~/.kube/lab02-config apply -f infra-local/argocd-app.yaml
   kubectl --kubeconfig ~/.kube/lab02-config get pods,svc -n nt548-lab2
   curl -s http://localhost:30080/health && curl -s http://localhost:30080/api/summary
   ```
4. Dọn dẹp sau khi chụp minh chứng: `KIND_EXPERIMENTAL_PROVIDER=podman kind delete cluster --name nt548-lab2 --kubeconfig ~/.kube/lab02-config && rm -f ~/.kube/lab02-config`.

---

## 7. Tài Liệu Liên Quan

- **Thiết kế kiến trúc 3 pipeline & sơ đồ 16:9:** [ARCHITECTURE.md](./ARCHITECTURE.md)
- **Sổ tay vận hành 3 câu & Git Cheatsheet cho nhóm:** [RUNBOOK.md](./RUNBOOK.md)
- **Phân rã công việc & lịch trình (21/11/2026 – 10/12/2026):** [WBS.md](./WBS.md)
- **Kho mã nguồn nền tảng (Lab 01 — Terraform & CloudFormation):** `nt548-lab1`
