# Deploying TriageFlow on AWS EC2 (Ubuntu Free Tier)

## 1. Launch EC2 Instance
- AMI: Ubuntu Server 24.04 LTS (64-bit x86)
- Instance Type: `t2.micro` or `t3.micro`
- Security Group Inbound Rules:
  - SSH (22) from Your IP
  - HTTP (80) from `0.0.0.0/0`
  - HTTPS (443) from `0.0.0.0/0` (optional, if using Certbot/TLS)

## 2. Install Docker & Docker Compose on EC2
```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg git
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker $USER
newgrp docker
```

## 3. Clone Repository & Configure Environment
```bash
git clone <your-repo-url> triageflow
cd triageflow
cp backend/.env.example .env
nano .env  # Set SECRET_KEY and GEMINI_API_KEY
```

## 4. Start the Production Stack
```bash
docker compose up -d --build
```
The backend container automatically runs `alembic upgrade head`, seeds the demo tenant (`Acme Corp`), and starts Uvicorn behind Nginx on port 80.

## 5. Verify Deployment
- React UI: `http://<EC2_PUBLIC_IP>/`
- Swagger Docs: `http://<EC2_PUBLIC_IP>/docs`
- Health Check: `http://<EC2_PUBLIC_IP>/api/v1/auth/me`
