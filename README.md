# Automated API Testing Framework

This project has a FastAPI backend and a Vue frontend. The Docker setup packages the full stack into containers so it can run the same way on any machine.

## What the Docker setup contains

- `backend/Dockerfile` builds the FastAPI service.
- `frontend/Dockerfile` builds the Vue app and serves it with Nginx.
- `docker-compose.yml` starts MongoDB, the backend, and the frontend together.
- `.dockerignore` keeps secrets and local build output out of the image context.

## How I set it up

1. I kept the backend and frontend build steps close to how they already run locally.
2. I made the backend listen on `0.0.0.0:8000` inside the container so it is reachable from Docker.
3. I built the frontend in a Node stage and served the compiled `dist` folder from Nginx.
4. I added MongoDB as a container so the whole app can run locally without Atlas.
5. I added a short retry loop in the Mongo connection code so the backend can wait for MongoDB to finish starting.

## Run with Docker

From the project root:

```powershell
docker compose up --build
```

Open these URLs:

- Frontend: http://localhost:8080
- Backend health: http://localhost:8000/health

## Useful commands

```powershell
docker compose logs -f backend
docker compose logs -f frontend
docker compose down
```

## Notes

- The compose file uses the local MongoDB container by default.
- Your existing `backend/.env` is still useful for local non-Docker runs.
- Do not commit secrets into GitHub.