FROM node:24-slim
RUN npm install --global pnpm@11.15.1
WORKDIR /app
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ .
ARG BACKEND_URL=http://localhost:8000
ENV BACKEND_URL=$BACKEND_URL
ENV NEXT_TELEMETRY_DISABLED=1
RUN pnpm build
RUN chown -R node:node .next
ENV NODE_ENV=production
EXPOSE 3000
USER node
CMD ["sh", "-c", "exec pnpm start --hostname 0.0.0.0 --port ${PORT:-3000}"]
