## Using CloudFormation

Cloudformation is used do manage infrastructure for its simplicity and familiarity.

## Using Ansible

Ansible is used for cofiguration management and deploying AWS infrastructure for our website.

### Prerequisites

Install Ansible and dependencies.

- pipx
  pip install pipx
- ansible
  pipx install --include-deps ansible

### Deploying infrastructure with Ansible

Ansible is built on python and so requires python packages to work with aws cloud provider.

Ansibe creates its own venv, it expects boto3 and botocore to be installed within that venv so that is a manual inconvenience that is needed to get the deploymnet going. Solution is to use the ansible python and pip when installing said [requirements](./bin/requirements.txt).

#### Credentials

ansible vaults are used to stor access key and secret for machine user. These are used to autheticate into AWS for deployment. Ansible vaults, being encrypted, are safe to commit to GH.

#### Vault Variables for Frontend PII Injection

The following variables must be present in `aws/playbook/environment/vault.yml` for the frontend build to inject contact details at build time (keeping PII out of the committed source and JS bundle):

| Variable | Purpose |
|---|---|
| `vite_contact_email` | Contact email displayed on the resume page |
| `vite_contact_phone` | Contact phone number displayed on the resume page |
| `vite_contact_address` | Contact address displayed on the resume page |

To add these variables, decrypt the vault and add them:

```sh
ansible-vault edit aws/playbook/environment/vault.yml
```

Then add entries like:

```yaml
vite_contact_email: "your-email@example.com"
vite_contact_phone: "+1-555-123-4567"
vite_contact_address: "123 Main St, City, State"
```

#### Frontend and Backend Resource Dependencies

Ansible playbooks manage resource dependencies between different stacks by extracting resource outputs directly. This means if a playbook expects a stack to exist and contain a certain resource's information, order of deployment of playbooks is important.

- [base-infrastructure](./playbook/deploy-base-infrastructure.yml) is for resources shared between frontend and backend cloud resources.
- [frontend](./playbook/deploy-frontend.yml) is for resources needed to host the website user interface.
- [build-n-deploy](./playbook/build-n-upload-frontend.yml) is to compile the frontend and upload to front end resources.
- [backend-prerequisites](./playbook/deploy-backend-view-counter.yml) is for resources needed to deploy the backend view counter.

```sh
./aws/bin/deploy-base-infrastructure -e env=prod --ask-vault-pass
./aws/bin/deploy-frontend -e env=prod --ask-vault-pass
./aws/bin/build-n-upload-frontend -e env=prod --ask-vault-pass
./aws/bin/deploy-backend-view-counter -e env=prod --ask-vault-pass
```

### Handling Domain

- Namecheap was used to acquire a domain because I found cheaper deals there(pun intended).
- To transfer domain management to AWS, a Route35 nameserver was created and nameserverdomains were copied into Namecheap.
- Aliasing is used to create subdomains so that the same domain is used for different environments. It also ensures allows for a more professional apeal.

### Want To Mock Backend and Develop locally?

Use [this](../mock_backend/mock-server.py) mock server and update [this](../frontend/.env.development) file.

---

## OIDC Authentication Setup

The CI/CD pipeline authenticates to AWS using short-lived OIDC tokens via GitHub Actions, eliminating the need for long-lived IAM access keys.

### GitHub OIDC Provider

Register the following OIDC provider in your AWS account (one-time setup, shared across all environments):

- **Provider URL:** `https://token.actions.githubusercontent.com`
- **Audience:** `sts.amazonaws.com`

### IAM Role Trust Policy

Create one IAM role per environment (dev, qa, prod). Each role's trust policy must allow GitHub Actions to assume it, scoped to this repository.

**Example trust policy (replace `<AWS_ACCOUNT_ID>` with your account ID):**

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::<AWS_ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com"
        },
        "StringLike": {
          "token.actions.githubusercontent.com:sub": "repo:Bkekule/cloud-resume-challenge:*"
        }
      }
    }
  ]
}
```

The `sub` condition `repo:Bkekule/cloud-resume-challenge:*` grants access to all branches, tags, and pull requests in this repository. You can tighten this per environment — for example, scope the prod role to `repo:Bkekule/cloud-resume-challenge:ref:refs/tags/v*` so only version tags can assume it.

### Required IAM Permissions

Attach a policy to each role granting the permissions needed to deploy the CloudFormation stacks and supporting resources:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "CloudFormation",
      "Effect": "Allow",
      "Action": [
        "cloudformation:CreateStack",
        "cloudformation:UpdateStack",
        "cloudformation:DeleteStack",
        "cloudformation:DescribeStacks",
        "cloudformation:DescribeStackEvents",
        "cloudformation:DescribeStackResource",
        "cloudformation:DescribeStackResources",
        "cloudformation:GetTemplate",
        "cloudformation:ValidateTemplate",
        "cloudformation:CreateChangeSet",
        "cloudformation:ExecuteChangeSet",
        "cloudformation:DescribeChangeSet",
        "cloudformation:DeleteChangeSet",
        "cloudformation:ListStackResources"
      ],
      "Resource": "*"
    },
    {
      "Sid": "S3",
      "Effect": "Allow",
      "Action": [
        "s3:CreateBucket",
        "s3:DeleteBucket",
        "s3:PutBucketPolicy",
        "s3:GetBucketPolicy",
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject",
        "s3:ListBucket",
        "s3:PutBucketWebsite",
        "s3:PutBucketPublicAccessBlock",
        "s3:PutBucketVersioning",
        "s3:GetBucketLocation"
      ],
      "Resource": "*"
    },
    {
      "Sid": "Lambda",
      "Effect": "Allow",
      "Action": [
        "lambda:CreateFunction",
        "lambda:UpdateFunctionCode",
        "lambda:UpdateFunctionConfiguration",
        "lambda:DeleteFunction",
        "lambda:GetFunction",
        "lambda:GetFunctionConfiguration",
        "lambda:AddPermission",
        "lambda:RemovePermission",
        "lambda:InvokeFunction",
        "lambda:ListFunctions",
        "lambda:TagResource"
      ],
      "Resource": "*"
    },
    {
      "Sid": "DynamoDB",
      "Effect": "Allow",
      "Action": [
        "dynamodb:CreateTable",
        "dynamodb:DeleteTable",
        "dynamodb:DescribeTable",
        "dynamodb:UpdateTable",
        "dynamodb:PutItem",
        "dynamodb:GetItem",
        "dynamodb:UpdateItem",
        "dynamodb:DeleteItem",
        "dynamodb:Query",
        "dynamodb:Scan",
        "dynamodb:TagResource"
      ],
      "Resource": "*"
    },
    {
      "Sid": "APIGateway",
      "Effect": "Allow",
      "Action": [
        "apigateway:GET",
        "apigateway:POST",
        "apigateway:PUT",
        "apigateway:PATCH",
        "apigateway:DELETE"
      ],
      "Resource": "*"
    },
    {
      "Sid": "IAMPassRole",
      "Effect": "Allow",
      "Action": [
        "iam:PassRole",
        "iam:GetRole",
        "iam:CreateRole",
        "iam:DeleteRole",
        "iam:AttachRolePolicy",
        "iam:DetachRolePolicy",
        "iam:PutRolePolicy",
        "iam:DeleteRolePolicy",
        "iam:GetRolePolicy"
      ],
      "Resource": "*"
    },
    {
      "Sid": "CloudFront",
      "Effect": "Allow",
      "Action": [
        "cloudfront:CreateDistribution",
        "cloudfront:UpdateDistribution",
        "cloudfront:DeleteDistribution",
        "cloudfront:GetDistribution",
        "cloudfront:CreateInvalidation",
        "cloudfront:TagResource"
      ],
      "Resource": "*"
    },
    {
      "Sid": "Route53",
      "Effect": "Allow",
      "Action": [
        "route53:ChangeResourceRecordSets",
        "route53:GetHostedZone",
        "route53:ListResourceRecordSets"
      ],
      "Resource": "*"
    },
    {
      "Sid": "ACM",
      "Effect": "Allow",
      "Action": [
        "acm:DescribeCertificate",
        "acm:ListCertificates",
        "acm:RequestCertificate"
      ],
      "Resource": "*"
    }
  ]
}
```

### Step-by-Step Setup

**1. Create the OIDC provider in AWS (one-time)**

```bash
aws iam create-open-id-connect-provider \
  --url https://token.actions.githubusercontent.com \
  --client-id-list sts.amazonaws.com \
  --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
```

> If the provider already exists in your account, skip this step.

**2. Create an IAM role for each environment**

For each environment (dev, qa, prod):

1. In the AWS Console, go to **IAM → Roles → Create role**.
2. Select **Web identity** as the trusted entity type.
3. Choose `token.actions.githubusercontent.com` as the identity provider and `sts.amazonaws.com` as the audience.
4. Attach the permissions policy from the section above (or a scoped-down version appropriate for the environment).
5. Name the role descriptively, e.g. `cloud-resume-github-actions-dev`.
6. After creation, edit the trust policy to add the `StringLike` condition on `sub` as shown in the trust policy example above.

**3. Set GitHub Actions variables per environment**

In your GitHub repository, go to **Settings → Environments** and configure each environment (dev, qa, prod) with the following variables:

| Variable | Value |
|---|---|
| `AWS_DEPLOY_ROLE_ARN` | ARN of the IAM role created for that environment, e.g. `arn:aws:iam::<ACCOUNT_ID>:role/cloud-resume-github-actions-dev` |
| `AWS_REGION` | AWS region where resources are deployed, e.g. `us-east-1` |

These are referenced in the workflow as `${{ vars.AWS_DEPLOY_ROLE_ARN }}` and `${{ vars.AWS_REGION }}`.

### Environment Scoping

All three environments (dev, qa, prod) use OIDC authentication with separate IAM roles:

| Environment | Trigger | Suggested `sub` condition |
|---|---|---|
| dev | Pull request to `main` | `repo:Bkekule/cloud-resume-challenge:*` |
| qa | Push to `main` | `repo:Bkekule/cloud-resume-challenge:ref:refs/heads/main` |
| prod | Version tag (`v*`) | `repo:Bkekule/cloud-resume-challenge:ref:refs/tags/v*` |

Tightening the `sub` condition per environment reduces blast radius — a compromised PR workflow cannot assume the prod role.
