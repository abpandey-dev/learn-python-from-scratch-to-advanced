# Cloud Deploy Lab: Ship a Model API to AWS

Take the churn model from the courses and put it on the internet for real: a tested FastAPI service, packaged as a container, running on **AWS Lambda** behind an HTTPS URL, created with **Terraform**, deployed by **GitHub Actions** without storing any AWS keys, with logs, a cost alarm and a clean teardown.

This is the part most portfolios skip — and the part interviewers ask about: *"How did you deploy it? What does it cost? What happens when it breaks?"*

```
 your laptop ──git push──▶ GitHub Actions ──OIDC──▶ AWS
                             │ test → build → push    │
                             ▼                        ▼
                       Amazon ECR (image) ──▶ AWS Lambda ──▶ Function URL (HTTPS)
                                                  │
                                                  └──▶ CloudWatch Logs (JSON lines)
```

**Time:** about 3–4 hours. **Cost:** within the AWS free tier this should be free or a few cents — the lab sets a 1 USD budget alarm and ends with `terraform destroy`. **Do it after:** Project 7 (Ship It), the Engineering Toolbox course (Docker, CI/CD, packaging) and the MLOps topic.

| Folder / file | What it is |
|---|---|
| `train.py` | trains the churn pipeline and saves `app/model.joblib` |
| `app/main.py` | the FastAPI app: `/health`, `/predict`, `/predict/batch`, input validation, JSON request logs |
| `lambda_handler.py` | the Lambda entry point (Mangum turns Lambda events into web requests) |
| `tests/` | pytest suite, including a real Lambda Function URL event |
| `Dockerfile` | the Lambda container image (trains the model inside the image) |
| `scripts/invoke_local.py` | calls the container through Lambda's built-in emulator |
| `scripts/smoke_test.py` | checks the live URL after a deploy |
| `infra/` | Terraform: ECR, Lambda, Function URL, logs, budget, GitHub OIDC deploy role |
| `ci/deploy.yml` | the GitHub Actions deploy workflow to copy into your repo |

This repository runs [a check workflow](../.github/workflows/deploy-lab-check.yml) on every change: the unit tests, the real image built and invoked through the Lambda emulator, and `terraform validate`. So everything up to the AWS account itself is known to work.

---

## Step 0 — Set up safely (30 min)

1. **Make your own copy.** Fork this repository (or copy the `deploy-lab/` folder into a new repo of yours). Never use your employer's AWS account or data.
2. **AWS account.** Create one at aws.amazon.com if you don't have one. Then, before anything else:
   - turn on **MFA for the root user**, and stop using root for daily work;
   - create an admin user through **IAM Identity Center** (or an IAM user) for this lab;
   - pick the **Mumbai (ap-south-1)** region (or the one nearest you — change `region` everywhere).
3. **Install tools:** [Docker Desktop](https://docs.docker.com/get-docker/), the [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html), [Terraform](https://developer.hashicorp.com/terraform/install) and Python 3.12.
4. **Sign in from the terminal:** `aws configure sso` (Identity Center) or `aws configure` (IAM user), then check with `aws sts get-caller-identity`.

✅ **Checkpoint:** `aws sts get-caller-identity` prints your account id, and `docker run hello-world` works.

## Step 1 — Train and test locally (20 min)

```bash
cd deploy-lab
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python train.py            # prints rows and hold-out AUC (about 0.77)
pytest -q                  # 6 tests, including a real Lambda Function URL event
uvicorn app.main:app --reload      # then open http://127.0.0.1:8000/docs and try /predict
```

Read `app/main.py`: why is the model loaded lazily with `lru_cache`? Why does every request log one JSON line? Why `Literal[...]` and `Field(ge=..., le=...)` on the inputs?

✅ **Checkpoint:** 6 tests pass, and `python scripts/smoke_test.py http://127.0.0.1:8000` prints three PASS lines (run it from `scripts/`).

## Step 2 — Build the container and run it like Lambda does (20 min)

```bash
docker build --platform linux/amd64 --provenance=false -t churn-api:local .
docker run --rm -p 9000:8080 churn-api:local      # leave this running
cd scripts && python invoke_local.py              # in a second terminal
```

The AWS base image includes the **Lambda Runtime Interface Emulator**, so the exact image you'll ship answers Lambda-style events on port 9000. `--platform linux/amd64` matters on Apple-silicon Macs (the function runs on x86_64), and `--provenance=false` stops newer Docker versions adding metadata that Lambda rejects.

✅ **Checkpoint:** `RESULT: PASS`. Note the size with `docker image ls churn-api` — what makes it big, and what would you remove?

## Step 3 — Create the registry with Terraform (15 min)

```bash
cd infra
cp terraform.tfvars.example terraform.tfvars     # set alert_email; leave github_repo empty for now
terraform init
terraform apply -target=aws_ecr_repository.api   # only the registry first: Lambda needs an image to exist
```

Read `main.tf` top to bottom before you type `yes`. Every resource has a comment saying why it's there.

✅ **Checkpoint:** `terraform output ecr_repository_url` prints something like `123456789012.dkr.ecr.ap-south-1.amazonaws.com/churn-api`.

## Step 4 — Push the image (15 min)

```bash
REPO=$(terraform output -raw ecr_repository_url)
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin "${REPO%%/*}"
cd .. && docker build --platform linux/amd64 --provenance=false -t "$REPO:v1" . && docker push "$REPO:v1"
```

✅ **Checkpoint:** the image appears in the ECR console, with a vulnerability scan result.

## Step 5 — Create the function and its URL (15 min)

```bash
cd infra && terraform apply        # creates the role, log group, function, URL, budget
cd ../scripts && python smoke_test.py "$(cd ../infra && terraform output -raw function_url)"
```

The first request is slow (a **cold start**: Lambda starts a container and loads the model); the next ones are fast.

✅ **Checkpoint:** three PASS lines from your real HTTPS URL. 🎉 Your model is on the internet.

## Step 6 — Watch it run (20 min)

```bash
aws logs tail /aws/lambda/churn-api --follow --format short
```

- Find your JSON request lines, and the `REPORT` lines Lambda writes after each call: `Duration`, `Billed Duration`, `Memory Used`, and `Init Duration` on cold starts.
- In CloudWatch **Logs Insights**, query: `fields @timestamp, path, status, ms | filter event = "request" | stats avg(ms), max(ms), count() by path`.
- Experiment: set `memory_mb = 512` and `2048` in `terraform.tfvars`, apply, and compare cold-start and request times. More memory also means more CPU.

## Step 7 — Deploy on every push with GitHub Actions (40 min)

1. Set `github_repo = "your-user/your-repo"` in `terraform.tfvars` and `terraform apply`. This creates an **OIDC** trust so GitHub can get short-lived AWS credentials for **only your main branch** — no access keys stored anywhere. (If your account already has a GitHub OIDC provider, set `create_github_oidc_provider = false`.)
2. In your GitHub repo: **Settings → Secrets and variables → Actions → Variables**, add `AWS_DEPLOY_ROLE_ARN` (from `terraform output github_deploy_role_arn`) and `FUNCTION_URL`. Create an environment named `production` (you can require your own approval there).
3. Copy `ci/deploy.yml` to `.github/workflows/deploy.yml`, change something visible (for example the API `version` in `app/main.py`), commit and push to `main`.

✅ **Checkpoint:** the workflow runs tests → builds → pushes an image tagged with the commit SHA → updates the function → smoke-tests the live URL, all green.

## Step 8 — Break it on purpose (20 min)

Real confidence comes from seeing failures:

- Push a change that breaks a test — the deploy job never runs.
- Send `{"plan": "gold"}` to `/predict` — a 422 with a clear message, not a crash.
- Roll back: `aws lambda update-function-code --function-name churn-api --image-uri "$REPO:v1"` — instant, because every image is kept and tagged.

## Step 9 — Clean up (5 min)

```bash
cd infra && terraform destroy
```

Then check in the console that ECR, Lambda and the log group are gone. Keep the budget alarm if you like — it's free.

---

## If something goes wrong

| Symptom | Likely cause and fix |
|---|---|
| `Source image ... does not exist` on apply | push the image (Step 4) before the full apply, with the same `image_tag` |
| `image manifest ... media type not supported` | rebuild with `--provenance=false` and `--platform linux/amd64` |
| `403 Forbidden` from the URL | newer accounts also need a public invoke permission: `aws lambda add-permission --function-name churn-api --statement-id AllowInvokeViaUrl --action lambda:InvokeFunction --principal "*" --invoked-via-function-url` (update the AWS CLI if the flag is unknown) |
| Error about reserved concurrency | your account's concurrency limit is low (often 10 on new accounts); keep `max_concurrency = -1` |
| `Task timed out after 15 seconds` | a cold start on low memory; raise `memory_mb` |
| GitHub: `Not authorized to perform sts:AssumeRoleWithWebIdentity` | `github_repo` must be exactly `owner/repo`, and the workflow must run on `main` |

## Put it on your resume

- Deployed a churn-prediction API (FastAPI, scikit-learn) to AWS Lambda as a container image behind an HTTPS Function URL, with infrastructure in Terraform (ECR, IAM, Lambda, CloudWatch, budget alarm).
- Built a GitHub Actions pipeline that tests, builds, pushes and deploys on every merge using OIDC (no long-lived AWS keys), with a post-deploy smoke test and one-command rollback.
- Measured cold starts and latency from structured JSON logs in CloudWatch Logs Insights; tuned memory from N MB to N MB to cut cold starts from N s to N s.

## Interview questions about this lab

1. Why Lambda for this API instead of ECS, App Runner or an EC2 instance? When would you switch?
2. What is a cold start, what affects it, and how would you reduce it?
3. Why build the model inside the image, and what's the risk of training at build time in a real team?
4. How does OIDC let GitHub deploy without access keys? What stops another repository from using your role?
5. What did you do to control cost, and what would the bill look like at 1 million requests a day?
6. How would you add authentication to the public URL?
7. How do you roll back a bad deploy, and how fast is it?
8. Terraform: what is state, why must it not be committed, and where should a team keep it?
9. How would you monitor this in production — which metrics and alerts?
10. What would change to serve a model that's 2 GB, or that needs a GPU?

## Take it further

- Keep Terraform state in S3 with locking, as teams do.
- Add API keys or IAM auth (`authorization_type = "AWS_IAM"`), or put API Gateway in front for throttling and usage plans.
- Add a CloudWatch alarm on errors and p95 latency, with an SNS email.
- Load the model from S3 at start-up instead of baking it into the image, and compare cold starts.
- Deploy the same container to **Google Cloud Run** or **Azure Container Apps** and compare the experience.
