# ==============================================================================
# Healing Tourism — Frontend Dockerfile (ReactJS 19 + Vite + TypeScript Strict)
# Architecture: ADR-007 & ADR-008 | Node 22 Alpine
# ==============================================================================
FROM node:22-alpine

WORKDIR /app

COPY frontend/package*.json /app/
RUN npm ci --ignore-scripts || npm install --ignore-scripts

COPY --chown=node:node frontend/ /app/

USER node

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]
