# BÁO CÁO THỰC HÀNH 02

**Tên bài thực hành:** Quản lý và triển khai hạ tầng AWS và ứng dụng microservices với Terraform, CloudFormation, GitHub Actions, AWS CodePipeline và Jenkins (GitOps CI/CD)

- **Môn học:** Công nghệ DevOps và Ứng dụng (NT548)
- **Lớp:** NT548.R12
- **Giảng viên hướng dẫn:** ThS. Lê Anh Tuấn
- **Nhóm thực hiện:** Nhóm 06
- **Kho mã nguồn GitHub:** `https://github.com/helios-ryuu/nt548-lab2`

---

## THÀNH VIÊN THỰC HIỆN (NHÓM 06)

1. **Ngô Tiến Sỹ** (MSSV: `23521367`) - Tech Lead
2. **Trần Hồng Phúc** (MSSV: `23521222`) - App Dev & Test Support
3. **Điền Quốc Huy** (MSSV: `23520600`) - QA & Evidence
4. **Đặng Thế Long** (MSSV: `22520804`) - Diagrams, Report & Docs

**Điểm tự đánh giá:** 9.5 / 10

## ĐÁNH GIÁ KHÁC

- **Tổng thời gian thực hiện:** 3 tuần (21/11/2026 - 10/12/2026)
- **Phân chia công việc:**
  - **Ngô Tiến Sỹ (Tech Lead):** Kiểm thử quyền IAM thực tế trên AWS Learner Lab, xây dựng các workflow GitHub Actions, cấu hình S3 Remote State, tích hợp Checkov/cfn-lint/Taskcat, thiết lập cụm kind cách ly cùng Argo CD và SonarQube Cloud, kiểm toán dọn sạch tài nguyên AWS cuối phiên.
  - **Trần Hồng Phúc (App Dev & Test Support):** Phát triển 2 ứng dụng microservices mẫu bằng Python FastAPI (`service-a`, `service-b`), viết unit test kèm coverage (`pytest-cov`), tối ưu Dockerfile non-root và hỗ trợ kiểm thử các luồng CI/CD.
  - **Điền Quốc Huy (QA & Evidence):** Kiểm chứng toàn bộ quá trình chạy 3 pipeline trên GitHub Actions, AWS Console, SonarQube Cloud, Docker Hub, Argo CD và Kubernetes; thu thập log và chuẩn hóa bộ 24 ảnh minh chứng.
  - **Đặng Thế Long (Diagrams, Report & Docs):** Vẽ 3 sơ đồ kiến trúc pipeline trên Draw.io, biên soạn báo cáo thực hành theo mẫu Khoa MMT&TT, rà soát tài liệu hướng dẫn của dự án.
- **Ý kiến (Khó khăn & Đề xuất, kiến nghị):**
  - **Khó khăn gặp phải:** Tài khoản AWS Academy Learner Lab giới hạn ngân sách 50 USD và chặn quyền ở cấp IAM (`codebuild:ListProjects` bị AccessDenied, `LabRole` không có trust policy `codepipeline.amazonaws.com`, cấm `iam:CreateRole`), không thể chạy trực tiếp AWS CodeBuild và CodePipeline. Ngoài ra, khi triển khai cụm kind đa thành phần trên máy Fedora, pod `kube-proxy` gặp lỗi `fsnotify watcher init: too many open files` do giới hạn `fs.inotify.max_user_instances=1024`.
  - **Giải pháp đã áp dụng:** Nhóm giữ nguyên chuẩn cấu hình `cloudformation/buildspec.yml` và đẩy mã nguồn lên AWS CodeCommit thật (`nt548-lab2-cfn`), sau đó chạy quy trình `cfn-lint -> aws cloudformation package -> taskcat -> aws cloudformation deploy` qua GitHub Actions và lưu đầy đủ log kiểm chứng quyền IAM. Với môi trường local ở Câu 3, nhóm tách riêng `--kubeconfig ~/.kube/lab02-config` để bảo vệ cụm Kubernetes sẵn có và nâng giới hạn `fs.inotify` lên `8192` / `1048576`.
  - **Đề xuất, kiến nghị:** Khi hướng dẫn bài thực hành trên AWS Academy Learner Lab, có thể bổ sung sẵn phương án tham chiếu dùng GitHub Actions kết hợp AWS CodeCommit trong trường hợp tài khoản lab bị giới hạn CodeBuild/CodePipeline.

---

# BÁO CÁO CHI TIẾT

## Tổng quan mục tiêu và môi trường thực hành

Tiếp nối Bài thực hành 01 tập trung vào phần hạ tầng mạng AWS (VPC, Public/Private Subnet, Internet Gateway, NAT Gateway kèm Elastic IP, Route Tables, Security Groups và 2 máy chủ EC2), Bài thực hành 02 mở rộng sang lớp tự động hóa CI/CD và kiểm soát chất lượng, bảo mật tự động (DevSecOps) cho cả 3 phần:

- **Câu 1 (3 điểm):** Tự động hóa triển khai hạ tầng Terraform trên AWS bằng GitHub Actions, lưu state tập trung trên Amazon S3 và quét bảo mật mã nguồn IaC với Checkov.
- **Câu 2 (3 điểm):** Tự động hóa kiểm tra (`cfn-lint`, `Taskcat`) và triển khai CloudFormation Nested Stacks gắn với mã nguồn trên AWS CodeCommit.
- **Câu 3 (4 điểm):** Xây dựng quy trình CI/CD GitOps cho ứng dụng microservices sử dụng GitHub Actions, SonarQube Cloud, Docker Hub và Argo CD trên cụm Kubernetes local (`kind`).

Thông tin môi trường thực hành thống nhất của nhóm:

- **AWS Academy Learner Lab:** Account ID `883920785893`, Region `us-east-1` (`us-east-1a`), Role `LabRole`.
- **Máy trạm Linux (Fedora 44):** Podman `5.8.9`, `kind v0.33.0` (`KIND_EXPERIMENTAL_PROVIDER=podman`), `kubectl v1.37.0`, cụm `kind` riêng tại `~/.kube/lab02-config` hoàn toàn tách biệt với cụm 3-node sẵn có ở `~/.kube/config`.

---

## 1. Câu 1: Triển khai hạ tầng AWS bằng Terraform, GitHub Actions và Checkov (3 điểm)

### 1.1. Kiến trúc pipeline và nâng cấp từ Lab 01

So với Lab 01 chạy Terraform thủ công với file state cục bộ, sang Lab 02 runner của GitHub Actions chỉ tồn tại tạm thời trong mỗi lượt chạy. Vì vậy nhóm thực hiện 3 nâng cấp cốt lõi ở thư mục `terraform/` và workflow `.github/workflows/terraform.yml`:

- **S3 Remote State kèm Native Locking (`terraform/backend.tf`):** State được lưu tập trung tại bucket `nt548-lab2-tfstate-883920785893-us-east-1` (bật Versioning, mã hóa AES256 và chặn truy cập công khai), dùng thuộc tính `use_lockfile = true` sẵn có của Terraform mới nên không cần tạo thêm bảng DynamoDB. Nhờ lưu state trên S3, lệnh `terraform destroy` tự động luôn nắm đủ danh sách tài nguyên để thu hồi sạch sẽ.
- **7 GitHub Repository Secrets:** Cấu hình 3 khóa phiên tạm thời Learner Lab (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`) cùng 4 cấu hình hạ tầng (`TF_STATE_BUCKET`, `CFN_PACKAGE_BUCKET`, `MY_IP_CIDR`, `EC2_KEY_NAME`).
- **Tự động hóa 3 chế độ kích hoạt:** Mở Pull Request (hoặc `workflow_dispatch` với `action = plan`) sẽ quét bảo mật và chạy `terraform plan`; Merge vào `main` (hoặc `action = apply`) sẽ triển khai hạ tầng; kích hoạt thủ công `action = destroy` sẽ hủy toàn bộ 15 tài nguyên rồi chạy kiểm toán tự động SOP 5 (xác nhận 0 EC2, 0 NAT Gateway, 0 Elastic IP).

[VỊ TRÍ ĐẶT HÌNH: `diagrams/1-architecture-4x.png`]
*Hình 1: Sơ đồ kiến trúc pipeline Terraform CI/CD kết hợp Checkov và S3 Remote State (Câu 1).*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-01-s3-state.png`]
*Hình 2: Khởi tạo S3 bucket lưu Remote State (`nt548-lab2-tfstate-883920785893-us-east-1`) đã bật Versioning và Encryption.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-02-gh-secrets.png`]
*Hình 3: Cấu hình 7 GitHub Repository Secrets phục vụ triển khai Câu 1 và Câu 2.*

### 1.2. Bảo mật mã nguồn IaC với Checkov

Pipeline sử dụng job `security-and-validate` làm cổng kiểm soát bắt buộc (`soft-fail: false`) trước khi cấp quyền cho bước triển khai. Nhóm vừa sửa thật các lỗi bảo mật quan trọng trong module Terraform, vừa giải trình rõ các quy tắc đặc thù của Learner Lab trong `terraform/.checkov.yml`:

- **Các quy tắc đã khắc phục trực tiếp trong code Terraform:**
  - `CKV2_AWS_12` (Default Security Group): Khai báo `aws_default_security_group` không mở rule ingress/egress nào.
  - `CKV_AWS_79` (IMDSv2): Ép buộc `http_tokens = "required"` trên cả 2 EC2 để chống tấn công SSRF.
  - `CKV_AWS_8` và `CKV_AWS_135` (EBS Encryption & Optimized): Mã hóa ổ đĩa gốc `gp3` 8GB và bật `ebs_optimized = true`.
  - `CKV_AWS_130` (Subnet Public IP): Đặt `map_public_ip_on_launch = false` trên cả 2 subnet, chỉ cấp Public IP có kiểm soát cho Bastion Host.
  - `CKV_AWS_24` (SSH Ingress): Chỉ mở cổng 22 từ đúng `/32` cá nhân cho Public SG và dùng Security Group chaining cho Private SG.
  - `CKV_AWS_88` (EC2 Public IP): Chỉ skip inline tại đúng `aws_instance.public` (Bastion Host bắt buộc có Public IP), vẫn kiểm tra chặt `aws_instance.private`.
- **Các quy tắc cấu hình bỏ qua có lý do trong `.checkov.yml`:** Bỏ qua `CKV2_AWS_11` (VPC Flow Logs đòi hỏi tạo IAM Role và phát sinh phí CloudWatch), `CKV_AWS_126` (Detailed Monitoring phát sinh phí), `CKV2_AWS_41` (Learner Lab cấm tạo IAM Instance Profile tùy biến), `CKV_AWS_382` (cho phép egress `0.0.0.0/0` để test kết nối ra Internet từ Private EC2 qua NAT Gateway) và `CKV2_AWS_5` (cảnh báo giả do Security Group khai báo ở module `security_group` và gắn vào EC2 ở module `ec2`).

### 1.3. Kết quả thực thi, kiểm chứng và hủy hạ tầng

Khi mở Pull Request từ `feat/q1-terraform-cicd` vào `main`, cả 2 job đều chạy xanh. Checkov (image `ghcr.io/bridgecrewio/checkov:3.4.14`), `terraform fmt`, `terraform validate` hoàn tất trong 25 giây, và `terraform plan` xác nhận kế hoạch thêm mới 15 tài nguyên.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-03a-pr-summary.png`]
*Hình 4: Tổng quan Pull Request Câu 1 với cả 2 job Checkov Scan và Terraform Plan thành công.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-03b-checkov-pass.png`]
*Hình 5: Chi tiết Job 1 chạy Checkov Scan, kiểm tra định dạng và xác thực cấu hình Terraform thành công.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-03c-terraform-plan.png`]
*Hình 6: Kết quả Job 2 chạy `terraform plan` thành công trên nhánh Pull Request.*

Sau khi merge PR vào nhánh `main`, bước `Terraform Apply` tự động chạy hoàn tất trong 2 phút 36 giây, tạo đủ 15 tài nguyên (`vpc_id = vpc-0d8996167ec15f9ef`, `public_ec2_public_ip = 100.31.41.212`, `public_ec2_private_ip = 10.0.1.240`, `private_ec2_private_ip = 10.0.2.33`, `nat_eip = 100.61.52.74`). Nhóm tiếp tục đối chiếu trên AWS Console gồm VPC Resource Map, 2 EC2 Instance đang chạy và file state xuất hiện trong S3 bucket.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-04-gha-apply-green.png`]
*Hình 7: Log GitHub Actions chạy `terraform apply` thành công (15 tài nguyên) kèm danh sách Outputs.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-05a-vpc-resource-map.png`]
*Hình 8: AWS VPC Console (Resource Map) xác nhận cấu trúc 2 subnet, 2 route table, IGW và NAT Gateway.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-05b-ec2-instances.png`]
*Hình 9: AWS EC2 Console xác nhận 2 máy ảo (Public có IP công cộng, Private chỉ có IP nội bộ).*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-05c-s3-tfstate.png`]
*Hình 10: File `nt548-lab2/terraform.tfstate` được cập nhật tự động trên S3 bucket.*

Cuối phiên thực hành Câu 1, nhóm kích hoạt `workflow_dispatch` với `action = destroy`. Workflow xóa sạch toàn bộ 15 tài nguyên và chạy kiểm toán SOP 5 xác nhận 0 EC2, 0 NAT Gateway, 0 Elastic IP để bảo vệ ngân sách Learner Lab.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-06a-gha-dispatch-destroy.png`]
*Hình 11: Kích hoạt thủ công workflow Terraform CI/CD với tùy chọn `action = destroy` trên nhánh `main`.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q1/q1-06b-gha-destroy-green.png`]
*Hình 12: Kết quả hủy toàn bộ 15 tài nguyên và kiểm toán SOP 5 đạt trạng thái sạch 100%.*

---

## 2. Câu 2: Triển khai hạ tầng AWS bằng CloudFormation, CodeCommit và cfn-lint / Taskcat (3 điểm)

### 2.1. Kiến trúc Hybrid CI/CD và nâng cấp Nested Stacks từ Lab 01

Để đáp ứng yêu cầu tự động kiểm tra và triển khai CloudFormation Nested Stacks, thư mục `cloudformation/` kế thừa cấu trúc Root Stack (`main.yaml`) và 3 Nested Stacks (`templates/vpc.yaml`, `templates/security-groups.yaml`, `templates/ec2.yaml`) kèm 3 điều chỉnh quan trọng:

- **Dùng `TemplateURL` tương đối và `aws cloudformation package`:** Thay vì chạy `aws s3 sync` thủ công như Lab 01, `main.yaml` tham chiếu trực tiếp tới `./templates/*.yaml`. Trong pipeline, lệnh `aws cloudformation package` tự động đóng gói các template con, đẩy lên bucket `CFN_PACKAGE_BUCKET` và sinh ra file `packaged-template.yaml` cho bước triển khai. Cách này vừa đồng bộ version template, vừa tương thích trực tiếp với Taskcat.
- **Loại bỏ tên tài nguyên cố định cho Security Group và Launch Template:** Bỏ hậu tố tên tĩnh để CloudFormation tự sinh tên gắn với `${AWS::StackName}`, tránh xung đột trùng tên khi Taskcat tạo và xóa các stack kiểm thử `tCaT-*`.
- **Cấu hình Taskcat (`cloudformation/.taskcat.yml`) khóa duy nhất region `us-east-1`:** Ngăn Taskcat mặc định chạy đa vùng làm phát sinh nhiều NAT Gateway cùng lúc trên tài khoản 50 USD, đồng thời bổ sung bước rà soát xóa các stack `tCaT-*` nếu bị treo.

[VỊ TRÍ ĐẶT HÌNH: `diagrams/2-architecture-4x.png`]
*Hình 13: Sơ đồ kiến trúc pipeline CloudFormation Hybrid CI/CD kết hợp CodeCommit, cfn-lint và Taskcat (Câu 2).*

### 2.2. Kết quả khảo sát quyền AWS Learner Lab và phương án giải quyết

Trước khi dựng pipeline cho Câu 2, nhóm đã chạy kiểm tra thực tế quyền của tài khoản `voclabs` và `LabRole` bằng AWS CLI (kiểm thử lại vào 30/11/2026 và lưu toàn bộ log tại `docs/evidence/q2/sop0-aws-permissions.txt`). Kết quả ghi nhận cụ thể:

- **AWS CodeCommit (Được phép):** Tạo và truy cập thành công repository thật `nt548-lab2-cfn` trên vùng `us-east-1` bằng phương thức xác thực `git-remote-codecommit`.
- **AWS CodeBuild (Bị chặn):** Lệnh `aws codebuild list-projects` trả về lỗi `AccessDeniedException` do tài khoản Learner Lab không cấp quyền `codebuild:*`.
- **AWS CodePipeline và IAM (Bị chặn):** Kiểm tra `aws iam get-role --role-name LabRole` cho thấy `LabRole` chỉ trust các dịch vụ như `cloudformation.amazonaws.com`, `codecommit.amazonaws.com` và thiếu hoàn toàn `codebuild.amazonaws.com` lẫn `codepipeline.amazonaws.com`. Quyền tạo Role mới (`iam:CreateRole`) bị từ chối, và lệnh tạo CodePipeline với `LabRole` báo lỗi `InvalidStructureException: CodePipeline is not authorized to perform AssumeRole on role LabRole`.

Do không thể khởi tạo AWS CodeBuild và CodePipeline trên môi trường Learner Lab, nhóm triển khai **mô hình Hybrid**:

1. Viết đầy đủ cấu hình chuẩn `cloudformation/buildspec.yml` (`cfn-lint` -> `aws cloudformation package` -> `taskcat test run`) đúng theo đặc tả CodeBuild.
2. Vẫn sử dụng repository **AWS CodeCommit thật (`nt548-lab2-cfn`)** và tự động đồng bộ mã nguồn từ GitHub sang CodeCommit trong mỗi lượt chạy.
3. Sử dụng **GitHub Actions (`.github/workflows/cloudformation.yml`)** đảm nhiệm việc điều phối: đồng bộ CodeCommit -> kiểm tra tĩnh với `cfn-lint` và `validate-template` -> đóng gói lên S3 -> chạy `taskcat test run` trên vùng `us-east-1` -> triển khai Root Stack và 3 Nested Stacks lên AWS CloudFormation -> cung cấp `workflow_dispatch` hủy stack và kiểm toán SOP 5.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q2/q2-01-aws-iam-codebuild-limit.png`]
*Hình 14: Bằng chứng kiểm tra thực tế quyền IAM trên AWS Learner Lab cho thấy CodeCommit hoạt động nhưng CodeBuild và CodePipeline bị chặn.*

### 2.3. Kết quả kiểm thử, triển khai và dọn dẹp tài nguyên

Ở **Bước 1 (Pull Request `feat/q2-cfn-cicd -> main`)**, job đầu tiên hoàn tất trong 7 phút 55 giây: xác minh tồn tại repo CodeCommit `nt548-lab2-cfn`, chạy `cfn-lint` và `aws cloudformation validate-template`, đóng gói template lên S3 và chạy thành công `taskcat test run` trên `us-east-1` rồi tự dọn sạch stack test `tCaT-*`.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q2/q2-02-pr-cfnlint-taskcat-package.png`]
*Hình 15: GitHub Actions chạy xanh `cfn-lint`, `aws cloudformation package` và `taskcat` trên Pull Request Câu 2.*

Ở **Bước 2 (Merge PR vào `main`)**, workflow tự động đẩy mã nguồn sang AWS CodeCommit `nt548-lab2-cfn`, sau đó job triển khai hoàn tất trong 4 phút 18 giây (`Successfully created/updated stack - nt548-lab2-cfn-prod`), tạo VPC `vpc-061a4132c4f5997da`, Public EC2 IP `98.93.114.244`, Private EC2 IP `10.0.2.7` và NAT Gateway EIP `52.70.43.9`.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q2/q2-03-gha-cfn-deploy-green.png`]
*Hình 16: GitHub Actions triển khai thành công stack `nt548-lab2-cfn-prod` kèm bảng Outputs.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q2/q2-04a-codecommit-repo.png`]
*Hình 17: AWS CodeCommit Console hiển thị mã nguồn CloudFormation đã được đồng bộ vào repo `nt548-lab2-cfn`.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q2/q2-04b-cfn-nested-deployed.png`]
*Hình 18: AWS CloudFormation Console hiển thị Root Stack `nt548-lab2-cfn-prod` và 3 Nested Stacks đạt `CREATE_COMPLETE`.*

Ở **Bước 3 (Dọn dẹp cuối phiên)**, nhóm chạy `workflow_dispatch` với `action = destroy`. Stack production bị xóa sạch, các stack `tCaT-*` không còn tồn tại và kiểm toán SOP 5 xác nhận 0 tài nguyên phát sinh chi phí còn sót lại.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q2/q2-05-cleanup.png`]
*Hình 19: Log xóa stack CloudFormation và kiểm toán SOP 5 xác nhận không sót stack `tCaT-*` hay tài nguyên AWS.*

---

## 3. Câu 3: Quy trình CI/CD GitOps cho Microservices với GitHub Actions, SonarQube Cloud và Argo CD (4 điểm)

### 3.1. Kiến trúc ứng dụng Microservices và mô hình GitOps

Phần Câu 3 chạy hoàn toàn với chi phí 0 USD trên AWS bằng cách kết hợp CI trên đám mây (GitHub Actions + SonarQube Cloud + Docker Hub) và CD theo mô hình GitOps (Argo CD chạy trên cụm Kubernetes local `kind`). Mô hình tách biệt rõ trách nhiệm giữa CI và CD:

- **Ứng dụng mẫu (`microservices/`):** Gồm 2 dịch vụ Python FastAPI gọn nhẹ, đóng gói container chạy dưới quyền user không phải root (`appuser`, UID `10001`):
  - `service-a` (User Service, cổng `8001`): Cung cấp `/health` và `/api/users` (danh sách 4 thành viên nhóm).
  - `service-b` (Order Service, cổng `8002`): Cung cấp `/health`, `/api/orders` và endpoint tổng hợp `/api/summary` gọi nội bộ sang `http://service-a:8001/api/users` qua ClusterIP DNS để chứng minh giao tiếp liên dịch vụ trong Kubernetes, đồng thời xử lý ngoại lệ trả về HTTP 502 khi dịch vụ đích gặp sự cố.
- **Luồng CI (`.github/workflows/microservices.yml`):** Khi có push vào mã nguồn `service-a` hoặc `service-b`, Job 1 cài môi trường Python 3.12, chạy `pytest` kèm `--cov-report=xml:coverage.xml` cho cả 2 service rồi gửi kết quả về SonarQube Cloud (`SonarSource/sonarqube-scan-action@v5` với `sonar.qualitygate.wait=true`). Khi Quality Gate đạt, Job 2 build và đẩy image lên Docker Hub với 2 tag là 7 ký tự đầu của commit SHA và `latest`, sau đó bot tự động cập nhật tag mới vào `microservices/k8s/manifests.yaml` kèm hậu tố `[skip ci]` trong commit message và bộ lọc `paths` loại trừ thư mục `k8s/` để tránh vòng lặp kích hoạt lại CI.
- **Luồng CD (Argo CD GitOps):** Application `nt548-lab2-microservices` (khai báo trong `infra-local/argocd-app.yaml`) bật chế độ đồng bộ tự động (`automated`, `prune: true`, `selfHeal: true`), liên tục theo dõi thư mục `microservices/k8s` trên nhánh `main` và tự kéo manifest mới nhất về cụm `kind`. Nhờ cơ chế pull của GitOps, CI runner trên GitHub không cần giữ kubeconfig hay mở đường truyền ngược vào máy cá nhân.

[VỊ TRÍ ĐẶT HÌNH: `diagrams/3-architecture-4x.png`]
*Hình 20: Sơ đồ kiến trúc CI/CD GitOps cho ứng dụng Microservices (GitHub Actions + SonarQube Cloud + Argo CD + kind).*

### 3.2. Thiết lập cụm kind cách ly, Argo CD và SonarQube Cloud

- **Cô lập Kubernetes trên Fedora:** Trên máy đã có sẵn một cụm Kubernetes 3-node cấu hình tại `~/.kube/config`. Để bảo đảm an toàn tuyệt đối cho cụm sẵn có, nhóm dùng biến `KIND_EXPERIMENTAL_PROVIDER=podman` và luôn truyền cờ `--kubeconfig ~/.kube/lab02-config` cho mọi lệnh `kind` và `kubectl`. Trước và sau khi tạo cụm `nt548-lab2` (mở sẵn `extraPortMappings` cổng `30080`), nhóm kiểm tra `ls -l ~/.kube/config` cho thấy thời gian sửa đổi không thay đổi (`5638 Nov 14 23:33`).
- **Xử lý lỗi inotify trên cụm `kind`:** Trong lúc cài đặt Argo CD `v3.6.6` bằng manifest chính thức vào namespace `argocd`, các pod lõi gặp lỗi treo do `kube-proxy` crash với thông báo `fsnotify watcher init: too many open files`. Nhóm khắc phục bằng cách tăng `fs.inotify.max_user_instances=8192` và `fs.inotify.max_user_watches=1048576` rồi khởi động lại `kube-proxy` và `argocd-redis`, toàn bộ 7 pod của Argo CD chuyển sang `1/1 Running` ổn định.
- **Cấu hình SonarQube Cloud và Secrets:** Nhập dự án `helios-ryuu/nt548-lab2` lên `sonarcloud.io`, tắt chế độ **Automatic Analysis** trong Project Settings để tránh xung đột với quy trình phân tích dựa trên CI, đồng thời nạp đủ 3 secrets (`SONAR_TOKEN`, `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`) vào GitHub.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q3/q3-01-kind-argocd-ready.png`]
*Hình 21: Cụm `kind` cách ly (`nt548-lab2-control-plane` Ready) cùng toàn bộ pod Argo CD hoạt động và giữ nguyên `~/.kube/config` gốc.*

### 3.3. Kết quả thực thi CI/CD và kiểm chứng dịch vụ thực tế

Sau khi đẩy code lên nhánh `main` (commit `3905c3a`), quy trình chạy tự động trọn vẹn từ đầu tới cuối:

- **GitHub Actions:** Cả 2 job hoàn tất thành công trong 1 phút 41 giây (`Unit Test & SonarQube Cloud` hết 1m 09s, `Build, Push Docker Hub & Update GitOps Tag` hết 28s).
- **SonarQube Cloud:** Project `NT548 Lab 02 Microservices` đạt **Quality Gate: Passed** với chỉ số hạng A ở cả 3 mục Security (`0`), Reliability (`0`), Maintainability (`0`), Hotspots Reviewed `100%`, **Coverage `100%`** và **Duplications `0.0%`**.
- **Docker Hub:** Cả 2 repository công khai `heliosryuu/nt548-service-a` và `heliosryuu/nt548-service-b` đều nhận được image mới gắn tag `:3905c3a` và `:latest`.
- **Argo CD và Kubernetes:** Bot GitHub Actions tạo commit `fe978c5` (`chore(q3): update k8s image tags to 3905c3a [skip ci]`), ngay sau đó Argo CD tự đồng bộ 5 tài nguyên trong namespace `nt548-lab2` (Namespace, 2 Deployment, 2 Service) đạt trạng thái **`Healthy` và `Synced`**.
- **Kiểm tra ứng dụng thực tế:** Cả `pod/service-a` và `pod/service-b` đạt `1/1 Running`. Dịch vụ `service-a` mở ClusterIP nội bộ (`10.96.185.255:8001`), còn `service-b` mở NodePort `30080`. Gọi thử `curl -s http://localhost:30080/health` trả về `{"status": "ok", "service": "service-b"}` và `curl -s http://localhost:30080/api/summary` trả về đầy đủ danh sách `users` lấy từ `service-a` kết hợp với `orders` của `service-b`.

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q3/q3-02-gha-ci-green.png`]
*Hình 22: Workflow GitHub Actions (`Microservices CI/CD`) chạy xanh toàn bộ 2 job trong 1 phút 41 giây.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q3/q3-03-sonarqube-quality-gate.png`]
*Hình 23: Kết quả quét trên SonarQube Cloud đạt Quality Gate Passed với 100% Coverage và 0 lỗi.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q3/q3-04-dockerhub-images.png`]
*Hình 24: Hai container image `heliosryuu/nt548-service-a` và `heliosryuu/nt548-service-b` được đẩy lên Docker Hub.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q3/q3-05-argocd-synced.png`]
*Hình 25: Giao diện Argo CD v3.6.6 hiển thị ứng dụng `nt548-lab2-microservices` trạng thái `Healthy` và `Synced` theo commit `fe978c5`.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q3/q3-06-app-resources.png`]
*Hình 26: Kết quả `kubectl --kubeconfig ~/.kube/lab02-config get pods,svc -n nt548-lab2` cho thấy 2 pod chạy ổn định.*

[VỊ TRÍ ĐẶT HÌNH: `docs/evidence/q3/q3-07-curl-ok.png`]
*Hình 27: Kiểm thử API thực tế qua cổng NodePort `30080` xác nhận `service-b` gọi thành công `service-a`.*

Sau khi hoàn thành kiểm thử và lưu đủ minh chứng, nhóm xóa cụm demo bằng lệnh `kind delete cluster --name nt548-lab2 --kubeconfig ~/.kube/lab02-config` và xóa file `~/.kube/lab02-config` để trả lại trạng thái sạch cho máy trạm.

---

## 4. Khó khăn, giải pháp và Kết luận

Trong suốt bài thực hành, nhóm gặp hai trở ngại chính gồm giới hạn quyền IAM của AWS Academy Learner Lab (chặn CodeBuild/CodePipeline ở Câu 2) và lỗi cạn giới hạn `fs.inotify` của Podman rootless `kind` trên Fedora (ở Câu 3). Cả hai vấn đề đều được kiểm chứng nguyên nhân rõ ràng từ log hệ thống, xử lý triệt để bằng mô hình Hybrid (vẫn dùng CodeCommit thật kết hợp `buildspec.yml` và GitHub Actions) cùng cấu hình cô lập kubeconfig và tinh chỉnh kernel hợp lý.

Nhóm đã hoàn thành đầy đủ 100% các yêu cầu của Bài thực hành 02 cho cả 3 câu: hạ tầng Terraform và CloudFormation tự động hóa hoàn chỉnh, qua cổng kiểm tra Checkov / cfn-lint / Taskcat và được dọn sạch hoàn toàn trên AWS (0 EC2, 0 NAT Gateway, 0 Elastic IP, 0 Stack tồn đọng); đồng thời ứng dụng microservices chạy thông suốt qua quy trình GitOps hiện đại với GitHub Actions, SonarQube Cloud, Docker Hub và Argo CD.
