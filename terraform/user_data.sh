#!/bin/bash
set -euxo pipefail

dnf install -y docker nginx
systemctl enable --now docker
usermod -aG docker ec2-user

mkdir -p /usr/local/lib/docker/cli-plugins
curl -SL https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64 \
  -o /usr/local/lib/docker/cli-plugins/docker-compose
chmod +x /usr/local/lib/docker/cli-plugins/docker-compose

mkdir -p /usr/share/nginx/landing
cat > /usr/share/nginx/landing/index.html <<'HTML'
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>devops-notes</title>
</head>
<body>
  <h1>devops-notes</h1>
  <p>Provisioned with Terraform.Hi Elias!.</p>
</body>
</html>
HTML

# Replace the stock nginx.conf so only one server block answers on port 80
cat > /etc/nginx/nginx.conf <<'NGINX'
events { worker_connections 1024; }

http {
    include       /etc/nginx/mime.types;
    default_type  application/octet-stream;
    access_log    /var/log/nginx/access.log;
    sendfile      on;

    server {
        listen 80 default_server;
        server_name _;

        location = / {
            root /usr/share/nginx/landing;
            try_files /index.html =404;
        }

        location / {
            proxy_pass http://127.0.0.1:8000;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
    }
}
NGINX

nginx -t
systemctl enable --now nginx