# Docker deployment (Part 5)

Run on bscs25105-docker (192.168.5.30). UFW is disabled on this VM.

1. Create certs/web.crt and certs/web.key (self-signed, CN bscs25105-docker, SAN DNS:bscs25105-docker and IP:192.168.5.30). Do not commit them.
2. Copy .env.example to .env and fill in the values. Do not commit .env.
3. Put the built frontend in frontend-dist/.
4. docker compose up -d --build

Services: web (nginx:stable, only port 443 published), api (backend/DockerFile), db (mysql:8, named volume db_data). All are on the user-defined network lab-net.
